"""Score the saved answers of one complete run (cards RAG 5.2 to 5.7).

Usage: uv run --locked python -m ragdemo.eval.score VERSION SET

It reads `results/<version>/<set>/outputs.jsonl` of the eval runner (ARCHITECTURE.md
§2.12) and writes `results/<version>/<set>/scores.jsonl`, one line for each
question. It does not call `answer()` again (D-new-eval-05). The contract is in
ARCHITECTURE.md §2.18.
"""

from __future__ import annotations

import dataclasses
import json
import logging
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ragdemo.command import USAGE_EXIT_CODE, run_command
from ragdemo.contract import ContractError, check_result
from ragdemo.eval.hit import GoldSection, HitError, Source
from ragdemo.eval.hit import score as hit_score
from ragdemo.eval.questions import (
    SETS,
    Corpus,
    Question,
    QuestionsError,
    load_corpus,
    load_questions,
)
from ragdemo.eval.runner import (
    OUTPUTS_FILE,
    RESULTS_FOLDER,
    RUN_FILE,
    OutputLine,
    RunRecord,
)
from ragdemo.files import REPO_ROOT, problems, read_yaml_model, write_atomic

logger = logging.getLogger(__name__)

SCORES_FILE = "scores.jsonl"
EVAL_CONFIG = Path("config") / "eval.yaml"
USAGE = "usage: uv run --locked python -m ragdemo.eval.score VERSION SET (SET is dev or test)"

QuestionLoader = Callable[[str, Path], list[Question]]
CorpusLoader = Callable[[Path], Corpus]


class ScoreError(Exception):
    """The saved run cannot be scored. The text starts with `score: ` and gives the
    cause."""


class EvalConfig(BaseModel):
    """The evaluation parameters (`config/eval.yaml`, ARCHITECTURE.md §5.4). They
    are the same for each pipeline version, so that the versions are measured in
    the same way."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    section_hit_min_chars: int = Field(gt=0)


class ScoreSummary(NamedTuple):
    questions: int
    answerable: int
    page_hits: int
    section_hits: int
    multi: int
    multi_all_sections: int


def load_eval_config(root: Path = REPO_ROOT) -> EvalConfig:
    """Load `config/eval.yaml`, check it and log each parameter (RULES.md §7)."""
    config = read_yaml_model(
        root / EVAL_CONFIG, EvalConfig, "score: config/eval.yaml", ScoreError
    )
    for name, value in config.model_dump().items():
        logger.info("score: %s=%s", name, value)
    return config


def _questions(set_name: str, root: Path) -> list[Question]:
    return load_questions(set_name, root=root)  # type: ignore[arg-type]


def _read_outputs(
    folder: Path, label: str, questions: list[Question]
) -> list[OutputLine]:
    """The saved lines of a complete run, in question order. A run that is not
    complete or a wrong line stops the score."""
    record_path = folder / RUN_FILE
    if not record_path.is_file():
        raise ScoreError(
            f"score: {label}/{RUN_FILE}: file not found (run make run first)"
        )
    try:
        record = RunRecord.model_validate_json(record_path.read_bytes())
    except ValidationError as cause:
        raise ScoreError(
            f"score: {label}/{RUN_FILE}: not a correct run record: {problems(cause)}"
        ) from cause
    if record.finished_at is None:
        raise ScoreError(
            f"score: {label}: the run is not complete (run make run again)"
        )

    outputs_path = folder / OUTPUTS_FILE
    if not outputs_path.is_file():
        raise ScoreError(
            f"score: {label}/{OUTPUTS_FILE}: file not found (run make run again)"
        )
    lines: dict[str, OutputLine] = {}
    texts = outputs_path.read_text(encoding="utf-8").splitlines()
    for number, text in enumerate(texts, start=1):
        where = f"score: {label}/{OUTPUTS_FILE} line {number}"
        try:
            line = OutputLine.model_validate_json(text)
            check_result(line.result)
        except ValidationError as cause:
            raise ScoreError(
                f"{where}: not a correct line: {problems(cause)}"
            ) from cause
        except ContractError as cause:
            raise ScoreError(f"{where}: {cause}") from cause
        if line.id in lines:
            raise ScoreError(f"{where}: id {line.id!r} is two times in the file")
        lines[line.id] = line

    expected = [question.id for question in questions]
    if sorted(lines) != sorted(expected):
        missing = sorted(set(expected) - set(lines))
        extra = sorted(set(lines) - set(expected))
        raise ScoreError(
            f"score: {label}/{OUTPUTS_FILE}: the ids are not the ids of the set "
            f"(missing: {missing}, not in the set: {extra})"
        )
    return [lines[question_id] for question_id in expected]


def _gold(question: Question, corpus: Corpus) -> list[GoldSection]:
    gold = []
    for source in question.gold_sources:
        if source not in corpus.sections:
            raise ScoreError(
                f"score: {question.id}: gold source {source} is not in the corpus"
            )
        section = corpus.sections[source]
        gold.append(GoldSection(source, section.page_url, section.text))
    return gold


def score_question(
    question: Question, result: dict[str, Any], corpus: Corpus, config: EvalConfig
) -> dict[str, Any]:
    """The scores of one saved answer: one line of `scores.jsonl`."""
    hit = None
    if question.answerable:
        sources = [Source(s["url"], s["section"], s["text"]) for s in result["sources"]]
        try:
            hit = hit_score(
                sources, _gold(question, corpus), config.section_hit_min_chars
            )
        except HitError as cause:
            raise ScoreError(f"score: {question.id}: {cause}") from cause
    return {
        "id": question.id,
        "kind": question.kind,
        "answerable": question.answerable,
        "hit": None if hit is None else dataclasses.asdict(hit),
    }


def run(
    version: str,
    set_name: str,
    *,
    root: Path = REPO_ROOT,
    questions: QuestionLoader = _questions,
    corpus: CorpusLoader = load_corpus,
) -> ScoreSummary:
    """Score the complete run `results/<version>/<set_name>/` and write
    `scores.jsonl` next to `outputs.jsonl`."""
    label = f"{RESULTS_FOLDER}/{version}/{set_name}"
    folder = root / RESULTS_FOLDER / version / set_name
    config = load_eval_config(root)
    try:
        question_list = questions(set_name, root)
        corpus_index = corpus(root)
    except QuestionsError as cause:
        raise ScoreError(f"score: {cause}") from cause
    outputs = _read_outputs(folder, label, question_list)

    lines = [
        score_question(question, line.result, corpus_index, config)
        for question, line in zip(question_list, outputs, strict=True)
    ]
    write_atomic(
        folder / SCORES_FILE,
        "".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines).encode(
            "utf-8"
        ),
    )

    hits = [line["hit"] for line in lines if line["hit"] is not None]
    multi = [line["hit"] for line in lines if line["kind"] == "multi"]
    summary = ScoreSummary(
        questions=len(lines),
        answerable=len(hits),
        page_hits=sum(hit["page_hit"] for hit in hits),
        section_hits=sum(hit["section_hit"] for hit in hits),
        multi=len(multi),
        multi_all_sections=sum(hit["all_sections"] for hit in multi),
    )
    logger.info(
        "score: %s: %d questions, %d answerable: hit@4 page %d, section %d; "
        "all-sources@4 (multi) %d of %d; written to %s/%s",
        label,
        summary.questions,
        summary.answerable,
        summary.page_hits,
        summary.section_hits,
        summary.multi_all_sections,
        summary.multi,
        label,
        SCORES_FILE,
    )
    return summary


def main(arguments: list[str], **options: Any) -> int:
    if len(arguments) != 2 or arguments[1] not in SETS:
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT_CODE
    return run_command(
        [],
        USAGE,
        lambda: run(arguments[0], arguments[1], **options),
        ScoreError,
        logger,
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
