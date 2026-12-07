"""The question sets `questions/dev.jsonl` and `questions/test.jsonl`: read them,
check them against `corpus-v1` and the plan, and give the questions.

Usage: uv run --locked python -m ragdemo.eval.questions [--complete] SET [SET] [SET]

The eval runner reads the questions with `load_questions`. The command runs
`check_sets`. The contract is in ARCHITECTURE.md §2.8.
"""

from __future__ import annotations

import csv
import json
import logging
import re
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict, ValidationError

from ragdemo.command import USAGE_EXIT_CODE, run_command
from ragdemo.files import REPO_ROOT, parse_json, problems, sha256
from ragdemo.ingest.raw import REGIONS, Region
from ragdemo.ingest.topics import load_topics

logger = logging.getLogger(__name__)

# test-v2: the second frozen test set, for fixed-v2 (PLAN.md R-18, D-new-fixedv2-02).
SetName = Literal["dev", "test", "test-v2"]
SETS: tuple[SetName, ...] = get_args(SetName)
Kind = Literal["single", "trap", "multi", "unanswerable"]
KINDS: tuple[Kind, ...] = get_args(Kind)

# The number of questions of each kind in each set (PLAN.md R-07, cards RAG 3.2 to
# 3.6). The dev set grew from 15 to 35 questions, in the proportions of the test
# set (card RAG 3.9, D-new-fixedv1-10). The owner check dropped d-trap-07, so it
# has 34 (card RAG 3.10, D-new-fixedv1-14).
PLAN_COUNTS: dict[SetName, dict[Kind, int]] = {
    "dev": {"single": 12, "trap": 8, "multi": 7, "unanswerable": 7},
    "test": {"single": 15, "trap": 10, "multi": 8, "unanswerable": 7},
    "test-v2": {"single": 15, "trap": 10, "multi": 8, "unanswerable": 7},
}
# The askers of the trap questions of a test set, by region (card RAG 3.4; test-v2:
# the same, D-new-fixedv2-02).
TRAP_ASKERS: dict[str, dict[Region, int]] = {
    "test": {"GB": 5, "NI": 5},
    "test-v2": {"GB": 5, "NI": 5},
}
NOT_COVERED = "not covered"
ID_PREFIX: dict[SetName, str] = {"dev": "d", "test": "t", "test-v2": "v"}
ID_PATTERN = re.compile(r"(?P<prefix>[dtv])-(?P<kind>[a-z]+)-\d{2}")
# The checks between two sets (ARCHITECTURE.md §2.8): no shared question text, and
# for the pairs below no shared topic (D-new-questions-01, D-new-fixedv2-02). test
# and test-v2 have the same topics with new questions.
TOPIC_SEPARATE: frozenset[frozenset[str]] = frozenset(
    {frozenset({"dev", "test"}), frozenset({"dev", "test-v2"})}
)
SAME = "same"
MANIFEST_COLUMNS = ("slug", "url", "region", "processed_sha256")
USAGE = (
    "usage: uv run --locked python -m ragdemo.eval.questions [--complete] SET [SET]"
    " [SET] (SET is dev, test or test-v2)"
)


class QuestionsError(Exception):
    """A question set or the corpus is not correct. The text gives the file and the
    cause."""


class Question(BaseModel):
    """One question of a set (ARCHITECTURE.md §3)."""

    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)

    id: str
    set: SetName
    kind: Kind
    asker_region: Region | None
    question: str
    gold_answer: str
    gold_sources: tuple[str, ...]
    answerable: bool
    notes: str


@dataclass(frozen=True)
class CorpusSection:
    """One section of `corpus-v1`, found by its gold source `<section url>#<anchor>`."""

    page_url: str
    region: Region
    text: str
    title: str | None = None
    heading: str | None = None
    level: int | None = None
    url: str | None = None


@dataclass(frozen=True)
class Corpus:
    """The sections of `corpus-v1` and the topics of its pages."""

    sections: Mapping[str, CorpusSection]
    # The topic names of each page URL (data/topics.csv).
    page_topics: Mapping[str, tuple[str, ...]]
    # The topic names whose `difference` is not "same".
    differing_topics: frozenset[str]

    def topics(self, question: Question) -> set[str]:
        """The topics of the gold source pages of `question`. A gold source that is
        not in the corpus has no topic (the checks of one question report it)."""
        return {
            topic
            for source in question.gold_sources
            if source in self.sections
            for topic in self.page_topics[self.sections[source].page_url]
        }

    def differs(self, source: str) -> bool:
        """True when the page of the gold source `source` is in a topic with a GB/NI
        difference."""
        topics = self.page_topics[self.sections[source].page_url]
        return bool(set(topics) & self.differing_topics)


def load_corpus(root: Path = REPO_ROOT) -> Corpus:
    """The corpus index of `data/manifest.csv`, `data/processed/` and
    `data/topics.csv`. Each processed file must have the `sha256` of its manifest
    row."""
    manifest_path = root / "data" / "manifest.csv"
    if not manifest_path.is_file():
        raise QuestionsError("questions: data/manifest.csv: file not found")
    with manifest_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        missing = [c for c in MANIFEST_COLUMNS if c not in (reader.fieldnames or [])]
    if missing:
        raise QuestionsError(
            f"questions: data/manifest.csv: column not found: {', '.join(missing)}"
        )

    listed: set[tuple[str, str]] = set()
    sections: dict[str, CorpusSection] = {}
    for row in rows:
        region = row["region"]
        if region not in REGIONS:
            raise QuestionsError(
                f"questions: data/manifest.csv: {row['slug']}: unknown region "
                f"{region!r}"
            )
        listed.add((region, row["slug"]))
        label = f"data/processed/{region}/{row['slug']}.json"
        path = root / label
        if not path.is_file():
            raise QuestionsError(
                f"questions: {label}: no processed file for the manifest row"
            )
        data = path.read_bytes()
        if sha256(data) != row["processed_sha256"]:
            raise QuestionsError(
                f"questions: {label}: sha256 is not equal to processed_sha256 of "
                f"data/manifest.csv (the corpus is not corpus-v1)"
            )
        for source, section in _page_sections(data, label, row["url"], region):
            if source in sections:
                raise QuestionsError(
                    f"questions: {label}: gold source {source} is two times in the corpus"
                )
            sections[source] = section

    for region in REGIONS:
        for path in sorted((root / "data" / "processed" / region).glob("*.json")):
            if (region, path.stem) not in listed:
                raise QuestionsError(
                    f"questions: data/processed/{region}/{path.name}: no row in "
                    f"data/manifest.csv"
                )

    topics = load_topics(
        root / "data" / "topics.csv", "questions: data/topics.csv", QuestionsError
    )
    page_topics: dict[str, list[str]] = {row["url"]: [] for row in rows}
    for topic in topics:
        for region in REGIONS:
            for url in topic.urls[region]:
                if url in page_topics:
                    page_topics[url].append(topic.name)
    for url, names in page_topics.items():
        if not names:
            raise QuestionsError(
                f"questions: data/topics.csv: the page {url} is in no topic"
            )
    return Corpus(
        sections=sections,
        page_topics={url: tuple(names) for url, names in page_topics.items()},
        differing_topics=frozenset(t.name for t in topics if t.difference != SAME),
    )


def _page_sections(
    data: bytes, label: str, url: str, region: Region
) -> list[tuple[str, CorpusSection]]:
    context = f"questions: {label}"
    page = parse_json(data, context, QuestionsError)
    try:
        if page["url"] != url:
            raise QuestionsError(
                f"{context}: 'url' is {page['url']!r}, data/manifest.csv has {url!r}"
            )
        return [
            (
                f"{section['url']}#{section['anchor']}",
                CorpusSection(
                    url,
                    region,
                    _string(section["text"]),
                    _string(page["title"]),
                    _string(section["heading"]),
                    _level(section["level"]),
                    _string(section["url"]),
                ),
            )
            for section in page["sections"]
        ]
    except (KeyError, TypeError) as cause:
        raise QuestionsError(
            f"{context}: unexpected form ({type(cause).__name__}: {cause})"
        ) from cause


def _string(value: object) -> str:
    if not isinstance(value, str):
        raise TypeError(f"section text is {type(value).__name__}, not str")
    return value


def _level(value: object) -> int:
    if type(value) is not int or not 1 <= value <= 3:
        raise TypeError(f"section level is {value!r}, not 1, 2 or 3")
    return value


def load_questions(set_name: SetName, *, root: Path = REPO_ROOT) -> list[Question]:
    """The questions of `questions/<set_name>.jsonl`, in file order, checked against
    the corpus and the rules of one set (ARCHITECTURE.md §2.8)."""
    return _load(set_name, root, load_corpus(root))


def check_sets(
    set_names: Sequence[str], *, complete: bool = False, root: Path = REPO_ROOT
) -> dict[str, dict[str, int]]:
    """Check each set, the plan counts and, for each two of the given sets, that they
    share no question text and, for the pairs of `TOPIC_SEPARATE`, no topic. Give the
    counts of each kind."""
    if not set_names or len(set(set_names)) != len(set_names):
        raise QuestionsError(f"questions: give each set one time: {list(set_names)}")
    unknown = [name for name in set_names if name not in SETS]
    if unknown:
        raise QuestionsError(f"questions: unknown set: {', '.join(unknown)}")

    corpus = load_corpus(root)
    loaded = {name: _load(name, root, corpus) for name in set_names}
    counts: dict[str, dict[str, int]] = {}
    for name, questions in loaded.items():
        counts[name] = _check_counts(name, questions, complete)
    names = [name for name in SETS if name in loaded]
    for number, first in enumerate(names):
        for second in names[number + 1 :]:
            _check_between_sets(first, loaded[first], second, loaded[second], corpus)

    for name, kinds in counts.items():
        logger.info(
            "questions: %s: %d questions: %s",
            name,
            sum(kinds.values()),
            ", ".join(f"{kind} {kinds[kind]}" for kind in KINDS),
        )
    logger.info(
        "questions: done: %s%s", ", ".join(set_names), " (complete)" if complete else ""
    )
    return counts


def _load(set_name: str, root: Path, corpus: Corpus) -> list[Question]:
    label = f"questions/{set_name}.jsonl"
    path = root / label
    if not path.is_file():
        raise QuestionsError(f"questions: {label}: file not found")
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as cause:
        raise QuestionsError(f"questions: {label}: not UTF-8 ({cause})") from cause

    found: list[str] = []
    questions: list[Question] = []
    first_line_of_id: dict[str, int] = {}
    first_line_of_text: dict[str, int] = {}
    # Split at "\n" only: str.splitlines also splits at characters such as U+2028,
    # which can be in a JSON string.
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    for number, line in enumerate(lines, start=1):
        question, name, line_problems = _read_line(line, set_name, corpus)
        if question is not None:
            if question.id in first_line_of_id:
                line_problems.append(
                    f"id is also on line {first_line_of_id[question.id]}"
                )
            first_line_of_id.setdefault(question.id, number)
            key = _text_key(question.question)
            if key in first_line_of_text:
                line_problems.append(
                    f"same question text as line {first_line_of_text[key]}"
                )
            first_line_of_text.setdefault(key, number)
            questions.append(question)
        found.extend(f"line {number} ({name}): {p}" for p in line_problems)
    if found:
        raise QuestionsError(
            f"questions: {label}: {len(found)} problems:\n" + "\n".join(found)
        )
    return questions


def _read_line(
    line: str, set_name: str, corpus: Corpus
) -> tuple[Question | None, str, list[str]]:
    """The question of one line, its id ("?" when it has none) and its problems."""
    if not line.strip():
        return None, "?", ["empty line"]
    try:
        value = json.loads(line)
    except ValueError as cause:
        return None, "?", [f"not valid JSON ({cause})"]
    if not isinstance(value, dict):
        return None, "?", ["not a JSON object"]
    name = value["id"] if isinstance(value.get("id"), str) else "?"
    try:
        # JSON input: a JSON array becomes the tuple `gold_sources` in strict mode.
        question = Question.model_validate_json(line)
    except ValidationError as cause:
        return None, name, [problems(cause)]
    return question, name, _rule_problems(question, set_name, corpus)


def _rule_problems(question: Question, set_name: str, corpus: Corpus) -> list[str]:
    found: list[str] = []
    match = ID_PATTERN.fullmatch(question.id)
    if match is None:
        found.append("id must have the form <d|t|v>-<kind>-NN")
    else:
        if match["prefix"] != ID_PREFIX[set_name]:
            found.append(f"id must start with '{ID_PREFIX[set_name]}-' in {set_name}")
        if match["kind"] != question.kind:
            found.append(f"the kind in the id is not equal to kind {question.kind!r}")
    if question.set != set_name:
        found.append(f"set is {question.set!r} in questions/{set_name}.jsonl")
    if not question.question.strip():
        found.append("question is empty")
    if not question.gold_answer.strip():
        found.append("gold_answer is empty")
    if question.answerable != (question.kind != "unanswerable"):
        found.append(
            f"answerable must be {question.kind != 'unanswerable'} for kind "
            f"{question.kind!r}"
        )
    if question.kind == "unanswerable":
        if question.gold_answer != NOT_COVERED:
            found.append(f"gold_answer must be {NOT_COVERED!r} for kind 'unanswerable'")
        if question.gold_sources:
            found.append("gold_sources must be empty for kind 'unanswerable'")
        return found

    found.extend(_source_problems(question, corpus))
    source_count = len(question.gold_sources)
    if question.kind == "single" and source_count != 1:
        found.append(f"kind 'single' needs exactly 1 gold source, not {source_count}")
    if question.kind == "multi" and source_count < 2:
        found.append(f"kind 'multi' needs 2 or more gold sources, not {source_count}")
    if question.kind == "trap":
        if source_count < 1:
            found.append("kind 'trap' needs 1 or more gold sources")
        if question.asker_region is None:
            found.append("kind 'trap' needs asker_region GB or NI")
        if not question.notes.strip():
            found.append("kind 'trap' needs the rule of the other region in notes")
        for source in question.gold_sources:
            if source in corpus.sections and not corpus.differs(source):
                found.append(
                    f"gold source {source}: kind 'trap' needs a page of a topic "
                    f"with a GB/NI difference"
                )
    return found


def _source_problems(question: Question, corpus: Corpus) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for source in question.gold_sources:
        if source in seen:
            found.append(f"gold source {source} is in the list two times")
        seen.add(source)
        section = corpus.sections.get(source)
        if section is None:
            found.append(
                f"gold source {source} is not a <section url>#<anchor> of corpus-v1"
            )
            continue
        if not section.text.strip():
            found.append(f"gold source {source}: the section has no text")
        if (
            question.asker_region is not None
            and section.region != question.asker_region
        ):
            found.append(
                f"gold source {source} is a {section.region} page, but asker_region "
                f"is {question.asker_region}"
            )
    return found


def _check_counts(
    name: str, questions: list[Question], complete: bool
) -> dict[str, int]:
    context = f"questions: questions/{name}.jsonl"
    kinds = Counter(q.kind for q in questions)
    plan = PLAN_COUNTS[name]
    counts = {kind: kinds[kind] for kind in KINDS}
    for kind in KINDS:
        if counts[kind] > plan[kind]:
            raise QuestionsError(
                f"{context}: {counts[kind]} {kind} questions, the plan has {plan[kind]}"
            )
        if complete and counts[kind] != plan[kind]:
            raise QuestionsError(
                f"{context}: {counts[kind]} {kind} questions, --complete needs "
                f"{plan[kind]}"
            )
    if complete and name in TRAP_ASKERS:
        askers = Counter(q.asker_region for q in questions if q.kind == "trap")
        for region, needed in TRAP_ASKERS[name].items():
            if askers[region] != needed:
                raise QuestionsError(
                    f"{context}: {askers[region]} trap questions with a {region} "
                    f"asker, --complete needs {needed}"
                )
    return counts


def _check_between_sets(
    first_name: str,
    first: list[Question],
    second_name: str,
    second: list[Question],
    corpus: Corpus,
) -> None:
    label = f"questions: questions/{first_name}.jsonl and questions/{second_name}.jsonl"
    # An id cannot be in two sets: the id prefix of each set is checked in each set.
    found: list[str] = []
    second_texts = {_text_key(q.question) for q in second}
    for question in first:
        if _text_key(question.question) in second_texts:
            found.append(
                f"question text of {question.id} is in both sets: {question.question!r}"
            )
    if frozenset({first_name, second_name}) in TOPIC_SEPARATE:
        first_topics = {t for q in first for t in corpus.topics(q)}
        second_topics = {t for q in second for t in corpus.topics(q)}
        for topic in sorted(first_topics & second_topics):
            found.append(f"topic {topic!r} is in both sets (D-new-questions-01)")
    if found:
        raise QuestionsError(f"{label}: {len(found)} problems:\n" + "\n".join(found))


def _text_key(text: str) -> str:
    """The question text with case and white space ignored."""
    return " ".join(text.split()).casefold()


def main(arguments: list[str], *, root: Path = REPO_ROOT) -> int:
    complete = arguments[:1] == ["--complete"]
    names = arguments[1:] if complete else arguments
    if (
        not 1 <= len(names) <= len(SETS)
        or len(set(names)) != len(names)
        or any(name not in SETS for name in names)
    ):
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT_CODE
    return run_command(
        [],
        USAGE,
        lambda: check_sets(names, complete=complete, root=root),
        QuestionsError,
        logger,
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
