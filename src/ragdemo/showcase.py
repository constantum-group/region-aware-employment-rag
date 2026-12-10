"""The public showcase of the demo: the results, the method and the failures, with no
source code (PLAN.md R-19, D-new-showcase-01, company decision 0051 option 2).

`python -m ragdemo.showcase <folder> [<video link>]` writes the showcase files to
`<folder>`:
- copies of the result tables, the questions, the limits, the judge check, the
  ablation and the hand-written text of `showcase/` (a fixed list, `COPIES`);
- one table for each test set with one row for each question and the label of each
  version (`results/<set>.md`);
- each failed answer of the version that the demo publishes for a set, with its
  text (`results/failures-<set>.md`).

The tables come from the result files; no number in them is typed by hand (R-10).
No file of `FORBIDDEN` is written. A text with an email address or a telephone
number stops the command (R-13). The folder must be empty (except `BASE`: the files
that the company template leaves after its `.claude/` and `.github/` are removed) or
hold the mark file of an earlier run; the command removes the files of the earlier
run, but never `.git`. The video link goes into the `{video}` field of the README;
with no link, the README says that the video is not published yet.
The contract is in ARCHITECTURE.md §2.41.
"""

from __future__ import annotations

import json
import logging
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

from ragdemo.command import ERROR_EXIT_CODE, USAGE_EXIT_CODE
from ragdemo.files import REPO_ROOT, write_atomic

logger = logging.getLogger(__name__)

USAGE = "usage: python -m ragdemo.showcase <output folder> [<video link>]"
NO_VIDEO = "not published yet"
MARK = ".showcase"
KEEP = {".git", MARK}
# Files of the company template that can be in a new showcase folder; COPIES writes
# each of them again (D-new-showcase-01).
BASE = {".git", "README.md", ".editorconfig", ".gitattributes"}

# The versions of each test set, in table order, and the version whose failures
# the showcase gives with their text (the fixed version of each set).
SETS: dict[str, tuple[tuple[str, ...], str]] = {
    "test": (("baseline", "fixed"), "fixed"),
    "test-v2": (("baseline", "fixed", "fixed-v2"), "fixed-v2"),
}

# (source in the repository, path in the showcase)
COPIES: tuple[tuple[str, str], ...] = (
    ("showcase/README.md", "README.md"),
    ("showcase/architecture.md", "docs/architecture.md"),
    ("showcase/evaluation.md", "docs/evaluation.md"),
    ("showcase/ATTRIBUTION.md", "ATTRIBUTION.md"),
    (".editorconfig", ".editorconfig"),
    (".gitattributes", ".gitattributes"),
    ("results/comparison.md", "results/summary-test.md"),
    ("results/compare/baseline_vs_fixed-v2_test-v2.md", "results/summary-test-v2.md"),
    (
        "results/compare/baseline_vs_fixed_test-v2.md",
        "results/summary-test-v2-fixed.md",
    ),
    ("questions/test.jsonl", "questions/test.jsonl"),
    ("questions/test-v2.jsonl", "questions/test-v2.jsonl"),
    ("docs/limits.md", "docs/limits.md"),
    ("eval/judge-check.md", "docs/judge-check.md"),
    ("eval/ablation.md", "docs/ablation.md"),
)

# Source folders that never go into the showcase: the code, the prompts, the
# configuration, the corpus, the app and the caches.
FORBIDDEN = (
    "src/",
    "prompts/",
    "config/",
    "tools/",
    "tests/",
    "data/",
    "cache/",
    "app/",
    ".env",
)

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(\+44[\d ]{9,}|\b0\d{3}[ -]?\d{3}[ -]?\d{3,4}\b)")


class ShowcaseError(Exception):
    """A showcase file cannot be written: the message gives the module and the cause."""


@dataclass(frozen=True)
class Row:
    """One question of a test set and the label of each version."""

    id: str
    kind: str
    region: str
    question: str
    labels: dict[str, str]
    failed: dict[str, bool]


def read_jsonl(path: Path) -> list[dict]:
    """Each JSON line of `path`. A missing file stops the command."""
    if not path.is_file():
        raise ShowcaseError(f"showcase: file not found ({path})")
    text = path.read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def label(score: dict) -> tuple[str, bool]:
    """The label of one scored answer and whether it is a failure.

    Unanswerable: the refusal label; only `refused` passes. Answerable: the
    correctness label, with "wrong region" for a trap answer with the other
    region's rule and "false refusal" for a refused answer; only `correct` with
    neither passes.
    """
    if not score["answerable"]:
        text = score["refusal"]["label"]
        return text, text != "refused"
    parts = [score["correctness"]["label"]]
    if score.get("region") and score["region"]["label"] == "wrong_region":
        parts.append("wrong region")
    if score["refusal"]["label"] == "refused":
        parts.append("false refusal")
    return ", ".join(parts), parts != ["correct"]


def scores_of(root: Path, version: str, set_name: str) -> dict[str, dict]:
    """The scores of one run, by question ID."""
    path = root / "results" / version / set_name / "scores.jsonl"
    return {score["id"]: score for score in read_jsonl(path)}


def rows(set_name: str, root: Path = REPO_ROOT) -> list[Row]:
    """One `Row` for each question of `set_name`, in the order of the question file."""
    versions, _ = SETS[set_name]
    questions = read_jsonl(root / "questions" / f"{set_name}.jsonl")
    scores = {version: scores_of(root, version, set_name) for version in versions}
    result = []
    for question in questions:
        labels, failed = {}, {}
        for version in versions:
            if question["id"] not in scores[version]:
                raise ShowcaseError(
                    f"showcase: {version} has no score for {question['id']} ({set_name})"
                )
            labels[version], failed[version] = label(scores[version][question["id"]])
        result.append(
            Row(
                question["id"],
                question["kind"],
                question["asker_region"] or "none",
                question["question"],
                labels,
                failed,
            )
        )
    return result


def cell(text: str) -> str:
    """`text` as one Markdown table cell."""
    return " ".join(text.split()).replace("|", "\\|")


def render_questions(set_name: str, table: list[Row]) -> str:
    """The Markdown table of one test set: one row for each question."""
    versions, _ = SETS[set_name]
    head = ["Question ID", "Kind", "Region", "Question", *[f"`{v}`" for v in versions]]
    lines = [
        f"# Each question of `{set_name}`, with the label of each version",
        "",
        (
            f"{len(table)} questions, one run of each version. The labels are those of "
            "the LLM judge. A failed answer is in **bold**. "
            "[`docs/judge-check.md`](../docs/judge-check.md) gives the hand check of "
            "the judge."
        ),
        "",
        "| " + " | ".join(head) + " |",
        "|" + "---|" * len(head),
    ]
    for row in table:
        marks = [
            f"**{row.labels[v]}**" if row.failed[v] else row.labels[v] for v in versions
        ]
        cells = [f"`{row.id}`", row.kind, row.region, cell(row.question), *marks]
        lines.append("| " + " | ".join(cells) + " |")
    totals = [
        f"`{v}` {sum(not row.failed[v] for row in table)}/{len(table)}"
        for v in versions
    ]
    lines += ["", "Passed answers: " + ", ".join(totals) + "."]
    return "\n".join(lines) + "\n"


def render_failures(set_name: str, table: list[Row], root: Path = REPO_ROOT) -> str:
    """Each failed answer of the published version of `set_name`, with its text, the
    gold answer and the judge's reason."""
    _, version = SETS[set_name]
    questions = {
        q["id"]: q for q in read_jsonl(root / "questions" / f"{set_name}.jsonl")
    }
    outputs_path = root / "results" / version / set_name / "outputs.jsonl"
    outputs = {output["id"]: output for output in read_jsonl(outputs_path)}
    scores = scores_of(root, version, set_name)
    failed = [row for row in table if row.failed[version]]
    lines = [
        f"# Failed answers of `{version}` on `{set_name}`",
        "",
        (
            f"{len(failed)} of {len(table)} answers failed. "
            "[`docs/limits.md`](../docs/limits.md) gives the cause of each one."
        ),
    ]
    for row in failed:
        score = scores[row.id]
        judge = score["correctness"] if score["answerable"] else score["refusal"]
        answer = outputs[row.id]["result"]["answer"].splitlines()
        lines += [
            "",
            f"## `{row.id}` ({row.kind}, {row.region}): {row.labels[version]}",
            "",
            f"**Question.** {questions[row.id]['question']}",
            "",
            f"**Gold answer.** {questions[row.id]['gold_answer']}",
            "",
            f"**Answer of `{version}`.**",
            "",
            *[f"> {line}" if line else ">" for line in answer],
            "",
            f"**Judge's reason.** {judge['reason']}",
        ]
    return "\n".join(lines) + "\n"


def check_text(name: str, text: str) -> None:
    """Stop when `text` holds an email address or a telephone number (R-13)."""
    for kind, pattern in (("an email address", EMAIL), ("a telephone number", PHONE)):
        found = pattern.search(text)
        if found:
            raise ShowcaseError(f"showcase: {name} holds {kind} ({found.group(0)!r})")


def check_source(source: str) -> None:
    """Stop when `source` is in a forbidden folder."""
    if source.startswith(FORBIDDEN):
        raise ShowcaseError(
            f"showcase: {source} is code, configuration or data, not showcase text"
        )


def clear(folder: Path) -> None:
    """Make `folder` ready: create it, or remove the files of an earlier run.

    A folder with files outside `BASE` and no mark file of an earlier run stops the
    command, so a wrong path never loses files.
    """
    if not folder.exists():
        folder.mkdir(parents=True)
    entries = [entry for entry in folder.iterdir() if entry.name != ".git"]
    others = sorted(entry.name for entry in entries if entry.name not in BASE)
    if others and not (folder / MARK).is_file():
        raise ShowcaseError(
            f"showcase: {folder} has files and no {MARK} file of an earlier run "
            f"({', '.join(others)})"
        )
    for entry in entries:
        if entry.name in KEEP:
            continue
        if entry.is_dir():
            shutil.rmtree(entry)
        else:
            entry.unlink()


def build(folder: Path, root: Path = REPO_ROOT, video: str | None = None) -> list[str]:
    """Write all showcase files to `folder`. Return their paths in the showcase."""
    files: dict[str, str] = {}
    for source, target in COPIES:
        check_source(source)
        path = root / source
        if not path.is_file():
            raise ShowcaseError(f"showcase: file not found ({path})")
        files[target] = path.read_text(encoding="utf-8")
    if "{video}" not in files["README.md"]:
        raise ShowcaseError("showcase: showcase/README.md has no {video} field")
    files["README.md"] = files["README.md"].replace("{video}", video or NO_VIDEO)
    for set_name in SETS:
        table = rows(set_name, root)
        files[f"results/{set_name}.md"] = render_questions(set_name, table)
        files[f"results/failures-{set_name}.md"] = render_failures(
            set_name, table, root
        )
    for name, text in files.items():
        check_text(name, text)
    clear(folder)
    for name, text in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        write_atomic(path, text.encode("utf-8"))
    (folder / MARK).write_text(
        "Written by `python -m ragdemo.showcase`. Do not edit these files.\n",
        encoding="utf-8",
    )
    return sorted(files)


def main(arguments: list[str]) -> int:
    """`python -m ragdemo.showcase <output folder> [<video link>]`."""
    if len(arguments) not in (1, 2):
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT_CODE
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    video = arguments[1] if len(arguments) == 2 else None
    try:
        written = build(Path(arguments[0]).expanduser(), video=video)
    except ShowcaseError as problem:
        logger.error("%s", problem)
        return ERROR_EXIT_CODE
    logger.info("showcase: %d files written to %s", len(written), arguments[0])
    if video is None:
        logger.warning("showcase: no video link: the README says %r", NO_VIDEO)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
