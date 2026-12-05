"""Tests of the table command and the integration contract with score.py
(card RAG 5.8, ARCHITECTURE.md §2.21). IDs T-table-18 and later."""

import csv
import json
import shutil
from pathlib import Path

import numpy
import pytest

from ragdemo.eval import score
from ragdemo.eval import table as table_module
from ragdemo.eval.table import (
    TableError,
    build_table,
    main,
    render_csv,
    render_markdown,
    write_compare,
    write_table,
)

DATA = Path(__file__).parent / "data" / "table"
RUN = {
    "version": "baseline",
    "set": "dev",
    "git_commit": "6d0f5922ad91941c709c8588d8f9176cc17cd445",
    "changed_files": [],
    "config_sha256": "a8",
    "questions_sha256": "23",
    "started_at": "2026-12-03T06:09:06.347102Z",
    "finished_at": "2026-12-03T06:10:27.200186Z",
    "forced": False,
}


def write_run(root, version="baseline", set_name="dev", **record):
    folder = root / "results" / version / set_name
    folder.mkdir(parents=True)
    (folder / "run.json").write_text(
        json.dumps({**RUN, "version": version, "set": set_name, **record}),
        encoding="utf-8",
    )
    shutil.copy(DATA / "sample-scores.jsonl", folder / "scores.jsonl")
    shutil.copy(DATA / "sample-outputs.jsonl", folder / "outputs.jsonl")
    return folder


def lines(name):
    text = (DATA / name).read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines()]


def test_write_table_writes_markdown_and_csv(tmp_path):
    """T-table-18: card RAG 5.8, ARCHITECTURE.md §2.21: the command writes
    table.md and table.csv next to scores.jsonl, with the text of render_markdown
    and render_csv; no temporary file stays."""
    folder = write_run(tmp_path)
    write_table("baseline", "dev", root=tmp_path)
    table = build_table(lines("sample-scores.jsonl"), lines("sample-outputs.jsonl"))
    record = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    markdown = render_markdown(
        table, title="Results: baseline on the dev set", run=record
    )
    assert (folder / "table.md").read_text(encoding="utf-8") == markdown
    assert (folder / "table.csv").read_text(encoding="utf-8") == render_csv(table)
    assert not list(folder.glob("*.tmp"))


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ("incomplete", "results/baseline/dev: the run is not complete"),
        ("no_scores", "results/baseline/dev/scores.jsonl: file not found"),
        ("no_run", "results/baseline/dev/run.json: file not found"),
        ("bad_line", "results/baseline/dev/scores.jsonl: line 2 is not JSON"),
        ("empty_line", "results/baseline/dev/scores.jsonl: line 2 is empty"),
        ("bad_record", "results/baseline/dev/run.json: not a correct run record"),
    ],
)
def test_write_table_errors(tmp_path, change, message):
    """T-table-19: RULES.md §7, ARCHITECTURE.md §2.21: an incomplete run, a missing
    file, a line that is not JSON, an empty line and a run.json that is not a run
    record (§2.12) are a TableError with the file and the cause; no table file."""
    folder = write_run(
        tmp_path, finished_at=None if change == "incomplete" else RUN["finished_at"]
    )
    if change == "no_scores":
        (folder / "scores.jsonl").unlink()
    if change == "no_run":
        (folder / "run.json").unlink()
    if change == "bad_line":
        text = (folder / "scores.jsonl").read_text(encoding="utf-8").splitlines()
        text[1] = "{not json"
        (folder / "scores.jsonl").write_text("\n".join(text), encoding="utf-8")
    if change == "empty_line":
        text = (folder / "scores.jsonl").read_text(encoding="utf-8").splitlines()
        text[1] = ""
        (folder / "scores.jsonl").write_text("\n".join(text), encoding="utf-8")
    if change == "bad_record":
        record = {key: value for key, value in RUN.items() if key != "questions_sha256"}
        (folder / "run.json").write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(TableError, match=f"^table: {message}"):
        write_table("baseline", "dev", root=tmp_path)
    assert not (folder / "table.md").exists()
    assert not (folder / "table.csv").exists()


def test_compare_writes_files_with_delta_zero(tmp_path):
    """T-table-20: card RAG 5.8 "compare works on dev", ARCHITECTURE.md §2.21: a
    run compared with itself writes results/compare/<A>_vs_<B>_<set>.md and .csv;
    each delta in the CSV is 0 or empty."""
    write_run(tmp_path)
    path = write_compare("baseline", "baseline", "dev", root=tmp_path)
    assert path == tmp_path / "results" / "compare" / "baseline_vs_baseline_dev.md"
    with open(path.with_suffix(".csv"), encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    deltas = [row["delta"] for row in rows]
    assert deltas and all(value in ("", "0", "0.0") for value in deltas)
    assert [value for value in deltas if value]  # numeric deltas exist, all 0
    assert "Comparison: baseline and baseline on the dev set" in path.read_text("utf-8")


@pytest.mark.parametrize(
    ("key", "value"), [("questions_sha256", "99"), ("set", "test")]
)
def test_compare_refuses_different_question_sets(tmp_path, key, value):
    """T-table-21: ARCHITECTURE.md §2.21: two runs with a different
    questions_sha256 or set are a TableError that names the key; no comparison
    file."""
    write_run(tmp_path)
    write_run(tmp_path, version="fixed", **{key: value})
    with pytest.raises(TableError, match=f"different {key}"):
        write_compare("baseline", "fixed", "dev", root=tmp_path)
    assert not (tmp_path / "results" / "compare").exists()


def test_compare_on_test_writes_the_published_comparison(tmp_path):
    """T-table-26: PLAN.md R-09, card RAG 8.2: `compare baseline fixed test`
    writes results/comparison.md and results/comparison.csv (one command), with
    the rows of render_compare_markdown; no file in results/compare/."""
    write_run(tmp_path, set_name="test")
    write_run(tmp_path, version="fixed", set_name="test")
    path = write_compare("baseline", "fixed", "test", root=tmp_path)
    assert path == tmp_path / "results" / "comparison.md"
    assert path.with_suffix(".csv").exists()
    text = path.read_text(encoding="utf-8")
    assert "Comparison: baseline and fixed on the test set" in text
    assert "A: baseline" in text and "B: fixed" in text
    assert not (tmp_path / "results" / "compare").exists()


@pytest.mark.parametrize(
    ("version_a", "version_b"),
    [("fixed", "baseline"), ("baseline", "baseline"), ("fixed", "fixed")],
)
def test_compare_on_test_accepts_only_baseline_then_fixed(
    tmp_path, version_a, version_b
):
    """T-table-27: PLAN.md R-08, R-09: on the test set, a comparison other than
    A=baseline, B=fixed is a TableError that names R-08; no comparison file."""
    write_run(tmp_path, set_name="test")
    write_run(tmp_path, version="fixed", set_name="test")
    with pytest.raises(TableError, match="only baseline and fixed"):
        write_compare(version_a, version_b, "test", root=tmp_path)
    assert not (tmp_path / "results" / "comparison.md").exists()
    assert not (tmp_path / "results" / "compare").exists()


@pytest.mark.parametrize(
    "arguments",
    [
        [],
        ["baseline"],
        ["baseline", "prod"],
        ["--compare", "a", "b"],
        ["--compare", "a", "b", "x"],
    ],
)
def test_main_usage(tmp_path, arguments, capsys):
    """T-table-22: ARCHITECTURE.md §2.5: wrong arguments print the usage and give
    exit code 2."""
    assert main(arguments, root=tmp_path) == 2
    assert "usage:" in capsys.readouterr().err


def test_main_exit_codes(tmp_path):
    """T-table-23: ARCHITECTURE.md §2.5: the command gives exit code 0 for a table
    and 1 for a TableError (a run that does not exist)."""
    write_run(tmp_path)
    assert main(["baseline", "dev"], root=tmp_path) == 0
    assert main(["--compare", "baseline", "baseline", "dev"], root=tmp_path) == 0
    assert main(["fixed", "dev"], root=tmp_path) == 1


def test_table_agrees_with_score_summary():
    """T-table-24: integration contract test (RULES.md §6 step 4, ARCHITECTURE.md
    §2.18, §2.21): on the sample run, the overall cells of the table give the same
    numbers as score.summarize; p50 and p95 are numpy.percentile of the latencies,
    rounded with round()."""
    scores, outputs = lines("sample-scores.jsonl"), lines("sample-outputs.jsonl")
    summary = score.summarize(scores)
    cells = {key: row["overall"] for key, row in build_table(scores, outputs).items()}
    assert cells["questions"].value == summary.questions
    assert (cells["hit_page"].part, cells["hit_page"].whole) == (
        summary.page_hits,
        summary.answerable,
    )
    assert (cells["hit_section"].part, cells["hit_section"].whole) == (
        summary.section_hits,
        summary.answerable,
    )
    correctness = cells["correctness"].value
    assert score._mean_correctness(summary.correctness) == (
        "none judged" if correctness is None else f"{correctness:.3f}"
    )
    assert (cells["all_sections"].part, cells["all_sections"].whole) == (
        summary.multi_all_sections,
        summary.multi,
    )
    assert cells["correctness_labels"].counts == {
        label: summary.correctness.get(label, 0)
        for label in ("correct", "partial", "wrong")
    }
    assert cells["refusal_labels_unanswerable"].counts == {
        label: summary.refusal_unanswerable.get(label, 0)
        for label in ("refused", "hedged", "answered")
    }
    assert (cells["refusal_correct"].part, cells["refusal_correct"].whole) == (
        summary.refusal_unanswerable.get("refused", 0),
        sum(summary.refusal_unanswerable.values()),
    )
    assert (cells["refusal_false"].part, cells["refusal_false"].whole) == (
        summary.refusal_answerable.get("refused", 0),
        sum(summary.refusal_answerable.values()),
    )
    assert cells["wrong_region"].part == summary.region.get("wrong_region", 0)
    assert cells["wrong_region"].whole == sum(summary.region.values())
    assert cells["other_region_sources"].part == summary.other_region_sources
    assert cells["faithfulness"].whole == summary.faithfulness_scored
    assert cells["faithfulness"].value == pytest.approx(
        summary.faithfulness_sum / summary.faithfulness_scored
    )
    no_value = cells["faithfulness_no_value"].counts
    assert no_value == {
        cause: summary.faithfulness_none.get(cause, 0) for cause in no_value
    }
    assert sum(no_value.values()) == sum(summary.faithfulness_none.values())
    assert cells["cited_answers"].part == summary.cited_answers
    # "none judged" (no citation) has no numerator (ARCHITECTURE.md §2.21, Cell).
    supported = summary.supported_citations if summary.citations else None
    assert cells["supported_citations"].part == supported
    assert cells["supported_citations"].whole == summary.citations
    latencies = [line["result"]["latency_ms"] for line in outputs]
    assert cells["latency_p50"].value == round(numpy.percentile(latencies, 50))
    assert cells["latency_p95"].value == round(numpy.percentile(latencies, 95))


def test_module_names_agree_with_the_runner_and_the_score():
    """T-table-25: integration contract (ARCHITECTURE.md §2.12, §2.18, §2.21): the
    command reads the file names of the runner and the score."""
    assert table_module.SCORES_FILE == score.SCORES_FILE == "scores.jsonl"
    assert table_module.OUTPUTS_FILE == "outputs.jsonl"
    assert table_module.RUN_FILE == "run.json"
