"""Results table and comparison of one evaluation run (card RAG 5.8).

Builds one table (metric x question group) from the parsed lines of
`scores.jsonl` and `outputs.jsonl`, renders it as Markdown and CSV, and
compares two tables. The table functions do no file I/O; the command at the end
of the module reads and writes the files. The contract is ARCHITECTURE.md §2.21
(made as an isolated component, RULES.md §6).
"""

import csv
import io
import json
import logging
import sys
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

import numpy
from pydantic import ValidationError

from ragdemo.command import USAGE_EXIT_CODE, run_command
from ragdemo.eval.questions import SETS
from ragdemo.eval.runner import (
    OUTPUTS_FILE,
    RESULTS_FOLDER,
    RUN_FILE,
    TEST_VERSIONS,
    RunRecord,
)
from ragdemo.eval.score import SCORES_FILE
from ragdemo.files import REPO_ROOT, problems, write_atomic

logger = logging.getLogger(__name__)


class TableError(Exception):
    """An input that the table cannot use. The text starts with `table: `."""

    def __init__(self, cause: str) -> None:
        super().__init__(f"table: {cause}")


class Cell(NamedTuple):
    value: float | None
    part: float | None
    whole: int | None
    counts: dict[str, int] | None
    text: str


Table = dict[str, dict[str, Cell]]


class Delta(NamedTuple):
    a: Cell
    b: Cell
    delta: float | None
    text: str


GROUPS = ("overall", "single", "trap", "multi", "unanswerable")
KINDS = ("single", "trap", "multi", "unanswerable")
ANSWERABLE_KINDS = ("single", "trap", "multi")

CORRECTNESS_LABELS = ("correct", "partial", "wrong")
CORRECTNESS_SCORE = {"correct": 1.0, "partial": 0.5, "wrong": 0.0}
REFUSAL_LABELS = ("refused", "hedged", "answered")
REGION_LABELS = ("wrong_region", "right_region", "no_rule")
FAITHFULNESS_CAUSES = ("no statements", "no sources")
CITATION_LABELS = ("supported", "not_supported")

NOT_APPLICABLE = "—"
NONE_JUDGED = "none judged"
# A run before D-new-fixedv2-07 item C has no first-text time.
NOT_MEASURED = "not measured"

# Keys of a scores line that are an object for an answerable kind, null otherwise.
ANSWERABLE_OBJECTS = ("hit", "correctness", "faithfulness", "citations")

# Row kinds: how a cell is written and how a delta is computed.
RATE, MEAN, COST, PERCENTILE, LABELS, COUNT = (
    "rate",
    "mean",
    "cost",
    "percentile",
    "labels",
    "count",
)


class _Row(NamedTuple):
    key: str
    name: str
    kind: str
    groups: tuple[str, ...]  # the groups where the metric is defined
    compute: Callable[[list[dict]], Cell]


# --- validation ---------------------------------------------------------------


def _is_number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _ids(lines: list[dict], name: str) -> list[str]:
    ids = []
    seen = set()
    for number, line in enumerate(lines, start=1):
        line_id = line.get("id")
        if not isinstance(line_id, str) or not line_id:
            raise TableError(f"{name} line {number} has no id")
        if line_id in seen:
            raise TableError(f"{name} has the id {line_id!r} two times")
        seen.add(line_id)
        ids.append(line_id)
    return ids


def _check_label(line_id: str, key: str, label: object, labels: tuple) -> None:
    if label not in labels:
        raise TableError(f"{line_id}: unknown {key} label {label!r}")


def _check_score(line: dict) -> None:
    line_id = line["id"]
    kind = line.get("kind")
    if kind not in KINDS:
        raise TableError(f"{line_id}: unknown kind {kind!r}")
    answerable = kind != "unanswerable"
    if line.get("answerable") is not answerable:
        raise TableError(
            f"{line_id}: answerable must be {answerable} for kind {kind!r}"
        )

    for key in ANSWERABLE_OBJECTS:
        _check_presence(line, key, must_be_object=answerable)
    _check_presence(line, "refusal", must_be_object=True)
    _check_presence(line, "region", must_be_object=kind == "trap")
    other = line.get("other_region_sources")
    if kind == "trap":
        if not _is_number(other) or other < 0:
            raise TableError(
                f"{line_id}: other_region_sources must be a number of 0 or more "
                f"for kind 'trap', not {other!r}"
            )
    elif other is not None:
        raise TableError(
            f"{line_id}: other_region_sources must be null for kind {kind!r}"
        )

    _check_label(line_id, "refusal", line["refusal"].get("label"), REFUSAL_LABELS)
    if kind == "trap":
        _check_label(line_id, "region", line["region"].get("label"), REGION_LABELS)
    if not answerable:
        return

    _check_label(
        line_id, "correctness", line["correctness"].get("label"), CORRECTNESS_LABELS
    )
    faithfulness = line["faithfulness"]
    value, cause = faithfulness.get("value"), faithfulness.get("cause")
    if value is None:
        _check_label(line_id, "faithfulness cause", cause, FAITHFULNESS_CAUSES)
    else:
        if not _is_number(value) or not 0 <= value <= 1:
            raise TableError(
                f"{line_id}: faithfulness value must be a number in [0, 1], "
                f"not {value!r}"
            )
        if cause is not None:
            raise TableError(
                f"{line_id}: faithfulness cause must be null when the value "
                f"is a number, not {cause!r}"
            )
    citations = line["citations"]
    count, supported = citations.get("citations"), citations.get("supported")
    for name, number in (("citations", count), ("supported", supported)):
        if not isinstance(number, int) or isinstance(number, bool) or number < 0:
            raise TableError(
                f"{line_id}: citations.{name} must be a whole number of 0 or more, "
                f"not {number!r}"
            )
    if supported > count:
        raise TableError(
            f"{line_id}: citations.supported ({supported}) is greater than "
            f"citations.citations ({count})"
        )
    for pair in citations.get("pairs", []):
        _check_label(line_id, "citation", pair.get("label"), CITATION_LABELS)


def _check_presence(line: dict, key: str, *, must_be_object: bool) -> None:
    value = line.get(key)
    where = f"{line['id']}: {key} must be"
    kind = line["kind"]
    if must_be_object and not isinstance(value, dict):
        raise TableError(f"{where} an object for kind {kind!r}, not {value!r}")
    if not must_be_object and value is not None:
        raise TableError(f"{where} null for kind {kind!r}")


def _check_output(line: dict) -> None:
    line_id = line["id"]
    result = line.get("result")
    if not isinstance(result, dict):
        raise TableError(f"{line_id}: outputs line has no result object")
    for key in ("cost_usd", "latency_ms"):
        value = result.get(key)
        if not _is_number(value) or value < 0:
            raise TableError(
                f"{line_id}: {key} must be a number of 0 or more, not {value!r}"
            )
    first = line.get("first_text_ms")
    if first is not None and (not _is_number(first) or first < 0):
        raise TableError(
            f"{line_id}: first_text_ms must be a number of 0 or more, not {first!r}"
        )


# --- cells --------------------------------------------------------------------


def _not_applicable() -> Cell:
    return Cell(None, None, None, None, NOT_APPLICABLE)


def _none_judged(whole: int = 0) -> Cell:
    return Cell(None, None, whole, None, NONE_JUDGED)


def _rate(part: int, whole: int) -> Cell:
    if whole == 0:
        return _none_judged()
    value = part / whole
    return Cell(value, part, whole, None, f"{value:.3f} ({part}/{whole})")


def _mean(values: list[float]) -> Cell:
    if not values:
        return _none_judged()
    part = sum(values)
    value = part / len(values)
    return Cell(value, part, len(values), None, f"{value:.3f} ({len(values)})")


def _labels(labels: list[str], order: tuple[str, ...]) -> Cell:
    if not labels:
        return _none_judged()
    counts = {label: labels.count(label) for label in order}
    text = " / ".join(str(counts[label]) for label in order)
    return Cell(None, None, len(labels), counts, text)


def _percentile(values: list[float], q: int) -> Cell:
    if not values:
        return _none_judged()
    value = round(float(numpy.percentile(values, q)))
    return Cell(value, None, len(values), None, str(value))


def _answerable(lines: list[dict]) -> list[dict]:
    return [line for line in lines if line["kind"] != "unanswerable"]


def _hit(key: str) -> Callable[[list[dict]], Cell]:
    def compute(lines: list[dict]) -> Cell:
        counted = [line for line in lines if line["hit"] is not None]
        return _rate(sum(line["hit"][key] is True for line in counted), len(counted))

    return compute


def _all_sections(lines: list[dict]) -> Cell:
    counted = [line for line in lines if line["kind"] == "multi"]
    return _rate(
        sum(line["hit"]["all_sections"] is True for line in counted), len(counted)
    )


def _correctness_lines(lines: list[dict]) -> list[str]:
    return [
        line["correctness"]["label"]
        for line in lines
        if line["correctness"] is not None
    ]


def _correctness(lines: list[dict]) -> Cell:
    return _mean([CORRECTNESS_SCORE[label] for label in _correctness_lines(lines)])


def _correctness_labels(lines: list[dict]) -> Cell:
    return _labels(_correctness_lines(lines), CORRECTNESS_LABELS)


def _unanswerable_refusals(lines: list[dict]) -> list[str]:
    return [
        line["refusal"]["label"] for line in lines if line["kind"] == "unanswerable"
    ]


def _refusal_correct(lines: list[dict]) -> Cell:
    labels = _unanswerable_refusals(lines)
    return _rate(labels.count("refused"), len(labels))


def _refusal_labels_unanswerable(lines: list[dict]) -> Cell:
    return _labels(_unanswerable_refusals(lines), REFUSAL_LABELS)


def _refusal_false(lines: list[dict]) -> Cell:
    labels = [line["refusal"]["label"] for line in _answerable(lines)]
    return _rate(labels.count("refused"), len(labels))


def _wrong_region(lines: list[dict]) -> Cell:
    labels = [line["region"]["label"] for line in lines if line["region"] is not None]
    return _rate(labels.count("wrong_region"), len(labels))


def _other_region_sources(lines: list[dict]) -> Cell:
    return _mean(
        [
            line["other_region_sources"]
            for line in lines
            if line["other_region_sources"] is not None
        ]
    )


def _faithfulness(lines: list[dict]) -> Cell:
    return _mean(
        [
            line["faithfulness"]["value"]
            for line in lines
            if line["faithfulness"] is not None
            and line["faithfulness"]["value"] is not None
        ]
    )


def _faithfulness_no_value(lines: list[dict]) -> Cell:
    counted = [line for line in lines if line["faithfulness"] is not None]
    if not counted:
        return _none_judged()
    causes = [
        line["faithfulness"]["cause"]
        for line in counted
        if line["faithfulness"]["value"] is None
    ]
    counts = {cause: causes.count(cause) for cause in FAITHFULNESS_CAUSES}
    text = ", ".join(f"{n} {cause}" for cause, n in counts.items() if n) or "0"
    return Cell(None, None, len(counted), counts, text)


def _citation_lines(lines: list[dict]) -> list[dict]:
    return [line["citations"] for line in lines if line["citations"] is not None]


def _cited_answers(lines: list[dict]) -> Cell:
    counted = _citation_lines(lines)
    cited = sum(
        any(pair["number"] >= 1 for pair in citations.get("pairs", []))
        for citations in counted
    )
    return _rate(cited, len(counted))


def _supported_citations(lines: list[dict]) -> Cell:
    counted = _citation_lines(lines)
    return _rate(
        sum(c["supported"] for c in counted), sum(c["citations"] for c in counted)
    )


def _questions(lines: list[dict]) -> Cell:
    return Cell(len(lines), None, len(lines), None, str(len(lines)))


def _cost_mean(lines: list[dict]) -> Cell:
    if not lines:
        return _none_judged()
    part = sum(line["cost_usd"] for line in lines)
    value = part / len(lines)
    return Cell(value, part, len(lines), None, f"${value:.6f}")


def _latency(q: int) -> Callable[[list[dict]], Cell]:
    def compute(lines: list[dict]) -> Cell:
        return _percentile([line["latency_ms"] for line in lines], q)

    return compute


def _first_text(q: int) -> Callable[[list[dict]], Cell]:
    def compute(lines: list[dict]) -> Cell:
        # `build_table` refuses a run with the time in some lines only.
        if lines and lines[0]["first_text_ms"] is None:
            return Cell(None, None, None, None, NOT_MEASURED)
        return _percentile([line["first_text_ms"] for line in lines], q)

    return compute


_EACH = GROUPS
_ANSWERABLE = ("overall", *ANSWERABLE_KINDS)

ROWS = (
    _Row("questions", "Questions", COUNT, _EACH, _questions),
    _Row("hit_page", "Hit@4 (page)", RATE, _ANSWERABLE, _hit("page_hit")),
    _Row("hit_section", "Hit@4 (section)", RATE, _ANSWERABLE, _hit("section_hit")),
    _Row(
        "all_sections",
        "All gold sections@4",
        RATE,
        ("overall", "multi"),
        _all_sections,
    ),
    _Row("correctness", "Correctness (mean)", MEAN, _ANSWERABLE, _correctness),
    _Row(
        "correctness_labels",
        "Correct / partial / wrong",
        LABELS,
        _ANSWERABLE,
        _correctness_labels,
    ),
    _Row(
        "refusal_correct",
        "Correct refusals",
        RATE,
        ("overall", "unanswerable"),
        _refusal_correct,
    ),
    _Row(
        "refusal_labels_unanswerable",
        "Refused / hedged / answered (unanswerable)",
        LABELS,
        ("overall", "unanswerable"),
        _refusal_labels_unanswerable,
    ),
    _Row("refusal_false", "False refusals", RATE, _ANSWERABLE, _refusal_false),
    _Row(
        "wrong_region",
        "Wrong-region answers",
        RATE,
        ("overall", "trap"),
        _wrong_region,
    ),
    _Row(
        "other_region_sources",
        "Other-region sources (mean)",
        MEAN,
        ("overall", "trap"),
        _other_region_sources,
    ),
    _Row("faithfulness", "Faithfulness (mean)", MEAN, _ANSWERABLE, _faithfulness),
    _Row(
        "faithfulness_no_value",
        "No faithfulness value",
        LABELS,
        _ANSWERABLE,
        _faithfulness_no_value,
    ),
    _Row(
        "cited_answers",
        "Answers with a citation",
        RATE,
        _ANSWERABLE,
        _cited_answers,
    ),
    _Row(
        "supported_citations",
        "Supported citations",
        RATE,
        _ANSWERABLE,
        _supported_citations,
    ),
    _Row("cost_mean", "Cost per question (mean, USD)", COST, _EACH, _cost_mean),
    _Row("latency_p50", "Latency p50 (ms)", PERCENTILE, _EACH, _latency(50)),
    _Row("latency_p95", "Latency p95 (ms)", PERCENTILE, _EACH, _latency(95)),
    _Row("first_text_p50", "First words p50 (ms)", PERCENTILE, _EACH, _first_text(50)),
    _Row("first_text_p95", "First words p95 (ms)", PERCENTILE, _EACH, _first_text(95)),
)


# --- public functions ---------------------------------------------------------


def build_table(scores: list[dict], outputs: list[dict]) -> Table:
    """Build the table (metric key -> group -> Cell) of one run."""
    if not scores or not outputs:
        raise TableError("no line")
    score_ids = _ids(scores, "scores")
    output_ids = _ids(outputs, "outputs")
    if set(score_ids) != set(output_ids):
        only_scores = sorted(set(score_ids) - set(output_ids))
        only_outputs = sorted(set(output_ids) - set(score_ids))
        raise TableError(
            "the ids of scores and outputs differ: "
            f"only in scores {only_scores}, only in outputs {only_outputs}"
        )
    for line in scores:
        _check_score(line)
    for line in outputs:
        _check_output(line)
    measured = {line.get("first_text_ms") is not None for line in outputs}
    if len(measured) > 1:
        raise TableError("first_text_ms is in some outputs lines only")

    results = {line["id"]: line["result"] for line in outputs}
    first_text = {line["id"]: line.get("first_text_ms") for line in outputs}
    lines = [
        {
            **line,
            "cost_usd": results[line["id"]]["cost_usd"],
            "latency_ms": results[line["id"]]["latency_ms"],
            "first_text_ms": first_text[line["id"]],
        }
        for line in scores
    ]
    by_group = {
        group: lines
        if group == "overall"
        else [line for line in lines if line["kind"] == group]
        for group in GROUPS
    }
    return {
        row.key: {
            group: row.compute(by_group[group])
            if group in row.groups
            else _not_applicable()
            for group in GROUPS
        }
        for row in ROWS
    }


def _run_header(run: dict) -> list[tuple[str, str]]:
    return [
        ("Version", str(run["version"])),
        ("Set", str(run["set"])),
        ("Git commit", str(run["git_commit"])[:7]),
        ("Started", str(run["started_at"])),
        ("Finished", str(run["finished_at"])),
        ("Forced", json.dumps(run["forced"])),
    ]


def render_markdown(table: Table, *, title: str, run: dict) -> str:
    """Render one table as Markdown: a title, the run header, the table."""
    out = [f"# {title}", ""]
    out += [f"- {name}: `{value}`" for name, value in _run_header(run)]
    out += ["", "| Metric | " + " | ".join(GROUPS) + " |"]
    out.append("|---|" + "---:|" * len(GROUPS))
    for row in ROWS:
        cells = " | ".join(table[row.key][group].text for group in GROUPS)
        out.append(f"| {row.name} | {cells} |")
    return "\n".join(out) + "\n"


def _csv_number(value: float | None) -> str:
    return "" if value is None else repr(value)


def _csv(header: list[str], rows: list[list[str]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return buffer.getvalue()


def render_csv(table: Table) -> str:
    """Render one table as CSV: one row for each metric and group."""
    rows = []
    for row in ROWS:
        for group in GROUPS:
            cell = table[row.key][group]
            rows.append(
                [
                    row.key,
                    group,
                    _csv_number(cell.value),
                    _csv_number(cell.part),
                    _csv_number(cell.whole),
                    cell.text,
                ]
            )
    return _csv(["metric", "group", "value", "part", "whole", "text"], rows)


def _signed(delta: float, decimals: int) -> str:
    rounded = round(delta, decimals)
    if rounded == 0:
        rounded = 0.0  # no "-0.000"
    return f"{rounded:+.{decimals}f}"


def _delta(row: _Row, a: Cell, b: Cell) -> Delta:
    if a.value is None or b.value is None or row.kind == LABELS:
        return Delta(a, b, None, NOT_APPLICABLE)
    delta = b.value - a.value
    if row.kind == COUNT:
        text = NOT_APPLICABLE
    elif row.kind == COST:
        text = _signed(delta, 6)
    elif row.kind == PERCENTILE:
        text = f"{delta:+d}"
    else:
        text = _signed(delta, 3)
    return Delta(a, b, delta, text)


def compare_tables(table_a: Table, table_b: Table) -> dict[str, dict[str, Delta]]:
    """Compare two tables of the same question set: B minus A for each cell."""
    for group in GROUPS:
        count_a = table_a["questions"][group].value
        count_b = table_b["questions"][group].value
        if count_a != count_b:
            raise TableError(
                f"the runs do not have the same questions: group {group!r} has "
                f"{count_a} questions in A and {count_b} in B"
            )
    return {
        row.key: {
            group: _delta(row, table_a[row.key][group], table_b[row.key][group])
            for group in GROUPS
        }
        for row in ROWS
    }


def _compare_rows(comparison: dict[str, dict[str, Delta]]):
    """The (row, group, delta) items that have a value: not `—` on both sides."""
    for row in ROWS:
        for group in GROUPS:
            delta = comparison[row.key][group]
            if delta.a.whole is None and delta.b.whole is None:
                continue
            yield row, group, delta


def render_compare_markdown(
    comparison: dict[str, dict[str, Delta]], *, title: str, run_a: dict, run_b: dict
) -> str:
    """Render a comparison as Markdown: the run headers, then one row per cell."""
    name_a = f"A: {run_a['version']}"
    name_b = f"B: {run_b['version']}"
    out = [f"# {title}", "", f"| | {name_a} | {name_b} |", "|---|---|---|"]
    for (name, value_a), (_, value_b) in zip(
        _run_header(run_a), _run_header(run_b), strict=True
    ):
        out.append(f"| {name} | `{value_a}` | `{value_b}` |")
    out += ["", f"| Metric | Group | {name_a} | {name_b} | Delta |"]
    out.append("|---|---|---:|---:|---:|")
    for row, group, delta in _compare_rows(comparison):
        out.append(
            f"| {row.name} | {group} | {delta.a.text} | {delta.b.text} | {delta.text} |"
        )
    return "\n".join(out) + "\n"


def render_compare_csv(comparison: dict[str, dict[str, Delta]]) -> str:
    """Render a comparison as CSV: the rows of the Markdown comparison."""
    rows = [
        [
            row.key,
            group,
            _csv_number(delta.a.value),
            _csv_number(delta.b.value),
            _csv_number(delta.delta),
            delta.a.text,
            delta.b.text,
        ]
        for row, group, delta in _compare_rows(comparison)
    ]
    return _csv(
        ["metric", "group", "a_value", "b_value", "delta", "a_text", "b_text"], rows
    )


# The command (ARCHITECTURE.md §2.21): read the files of a run, write the table.

TABLE_MD = "table.md"
TABLE_CSV = "table.csv"
COMPARE_FOLDER = "compare"
USAGE = (
    "usage: uv run --locked python -m ragdemo.eval.table VERSION SET\n"
    "       uv run --locked python -m ragdemo.eval.table --compare A B SET\n"
    "(SET is dev, test or test-v2)"
)


class Run(NamedTuple):
    """The files of one complete, scored run."""

    record: dict
    scores: list[dict]
    outputs: list[dict]


def _read_json(path: Path, label: str) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise TableError(f"{label}: file not found") from None
    except json.JSONDecodeError as cause:
        raise TableError(f"{label}: not JSON ({cause})") from cause


def _read_jsonl(path: Path, label: str) -> list[dict]:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise TableError(f"{label}: file not found") from None
    lines = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            raise TableError(f"{label}: line {number} is empty")
        try:
            lines.append(json.loads(line))
        except json.JSONDecodeError as cause:
            raise TableError(f"{label}: line {number} is not JSON ({cause})") from cause
    return lines


def read_run(root: Path, version: str, set_name: str) -> Run:
    """The run record, the scores and the outputs of `results/<version>/<set>/`.
    The run must be complete (`finished_at` not null) and scored."""
    folder = root / RESULTS_FOLDER / version / set_name
    label = f"{RESULTS_FOLDER}/{version}/{set_name}"
    record = _read_json(folder / RUN_FILE, f"{label}/{RUN_FILE}")
    try:
        checked = RunRecord.model_validate_json(json.dumps(record))
    except ValidationError as cause:
        raise TableError(
            f"{label}/{RUN_FILE}: not a correct run record: {problems(cause)}"
        ) from cause
    if checked.finished_at is None:
        raise TableError(f"{label}: the run is not complete")
    return Run(
        record,
        _read_jsonl(folder / SCORES_FILE, f"{label}/{SCORES_FILE}"),
        _read_jsonl(folder / OUTPUTS_FILE, f"{label}/{OUTPUTS_FILE}"),
    )


def write_table(version: str, set_name: str, *, root: Path = REPO_ROOT) -> Path:
    """Write `table.md` and `table.csv` of one run next to its `scores.jsonl`."""
    run = read_run(root, version, set_name)
    table = build_table(run.scores, run.outputs)
    folder = root / RESULTS_FOLDER / version / set_name
    title = f"Results: {version} on the {set_name} set"
    markdown = render_markdown(table, title=title, run=run.record)
    write_atomic(folder / TABLE_MD, markdown.encode("utf-8"))
    write_atomic(folder / TABLE_CSV, render_csv(table).encode("utf-8"))
    logger.info(
        "table: %s/%s/%s/%s and %s written",
        RESULTS_FOLDER,
        version,
        set_name,
        TABLE_MD,
        TABLE_CSV,
    )
    return folder / TABLE_MD


def write_compare(
    version_a: str, version_b: str, set_name: str, *, root: Path = REPO_ROOT
) -> Path:
    """Write the comparison of two runs on the same question set to
    `results/compare/<A>_vs_<B>_<set>.md` and `.csv`. On the test set, the only
    comparison is A=baseline, B=fixed (R-08), and it goes to the published
    `results/comparison.md` and `.csv` (R-09)."""
    if set_name == "test" and (version_a, version_b) != TEST_VERSIONS:
        raise TableError(
            f"compare: the test set compares only {' and '.join(TEST_VERSIONS)}, "
            f"in this order (R-08); not {version_a} and {version_b}"
        )
    run_a = read_run(root, version_a, set_name)
    run_b = read_run(root, version_b, set_name)
    for key in ("set", "questions_sha256"):
        if run_a.record.get(key) != run_b.record.get(key):
            raise TableError(
                f"compare: {version_a} and {version_b} have a different {key} "
                f"({run_a.record.get(key)!r}, {run_b.record.get(key)!r})"
            )
    comparison = compare_tables(
        build_table(run_a.scores, run_a.outputs),
        build_table(run_b.scores, run_b.outputs),
    )
    if set_name == "test":
        folder, name = root / RESULTS_FOLDER, "comparison"
    else:
        folder = root / RESULTS_FOLDER / COMPARE_FOLDER
        name = f"{version_a}_vs_{version_b}_{set_name}"
    folder.mkdir(parents=True, exist_ok=True)
    title = f"Comparison: {version_a} and {version_b} on the {set_name} set"
    markdown = render_compare_markdown(
        comparison, title=title, run_a=run_a.record, run_b=run_b.record
    )
    write_atomic(folder / f"{name}.md", markdown.encode("utf-8"))
    write_atomic(folder / f"{name}.csv", render_compare_csv(comparison).encode("utf-8"))
    logger.info(
        "table: %s and .csv written",
        (folder / f"{name}.md").relative_to(root).as_posix(),
    )
    return folder / f"{name}.md"


def main(arguments: list[str], *, root: Path = REPO_ROOT) -> int:
    if len(arguments) == 2 and arguments[1] in SETS:
        version, set_name = arguments
        return run_command(
            [],
            USAGE,
            lambda: write_table(version, set_name, root=root),
            TableError,
            logger,
        )
    if len(arguments) == 4 and arguments[0] == "--compare" and arguments[3] in SETS:
        _, version_a, version_b, set_name = arguments
        return run_command(
            [],
            USAGE,
            lambda: write_compare(version_a, version_b, set_name, root=root),
            TableError,
            logger,
        )
    print(USAGE, file=sys.stderr)
    return USAGE_EXIT_CODE


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
