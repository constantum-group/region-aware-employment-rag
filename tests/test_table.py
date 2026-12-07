"""Unit tests of table.py (card RAG 5.8). IDs T-table-NN; requirements: ARCHITECTURE.md §2.21."""

import copy
import json
from pathlib import Path

import pytest

from ragdemo.eval.table import (
    GROUPS,
    Cell,
    TableError,
    build_table,
    compare_tables,
    render_compare_csv,
    render_compare_markdown,
    render_csv,
    render_markdown,
)

HERE = Path(__file__).parent / "data" / "table"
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


def _answerable(line_id, kind, *, hit, correctness, refusal, faithfulness, citations):
    page, section, all_sections = hit
    return {
        "id": line_id,
        "kind": kind,
        "answerable": True,
        "hit": {
            "page_hit": page,
            "section_hit": section,
            "all_pages": page,
            "all_sections": all_sections,
            "source_count": 4,
        },
        "correctness": {"label": correctness, "reason": "r"},
        "refusal": {"label": refusal, "reason": "r"},
        "region": None,
        "other_region_sources": None,
        "faithfulness": faithfulness,
        "citations": citations,
    }


def fake_scores():
    """One line for each kind (the values of T-table-01)."""
    single = _answerable(
        "s1",
        "single",
        hit=(True, True, True),
        correctness="correct",
        refusal="answered",
        faithfulness={"value": 0.5, "cause": None},
        citations={
            "citations": 2,
            "supported": 1,
            "pairs": [
                {"number": 1, "url": "u1", "claim": "c", "label": "supported"},
                {"number": 0, "url": "u9", "claim": "", "label": "not_supported"},
            ],
        },
    )
    trap = _answerable(
        "t1",
        "trap",
        hit=(True, False, False),
        correctness="partial",
        refusal="refused",
        faithfulness={"value": None, "cause": "no statements"},
        citations={"citations": 0, "supported": 0, "pairs": []},
    )
    trap["region"] = {"label": "wrong_region", "reason": "r"}
    trap["other_region_sources"] = 2
    multi = _answerable(
        "m1",
        "multi",
        hit=(False, False, False),
        correctness="wrong",
        refusal="hedged",
        faithfulness={"value": 1.0, "cause": None},
        citations={
            "citations": 1,
            "supported": 1,
            "pairs": [{"number": 2, "url": "u2", "claim": "c", "label": "supported"}],
        },
    )
    unanswerable = {
        "id": "u1",
        "kind": "unanswerable",
        "answerable": False,
        "hit": None,
        "correctness": None,
        "refusal": {"label": "refused", "reason": "r"},
        "region": None,
        "other_region_sources": None,
        "faithfulness": None,
        "citations": None,
    }
    return [single, trap, multi, unanswerable]


def fake_outputs():
    values = {"s1": (0.001, 100), "t1": (0.002, 300), "m1": (0.003, 200)}
    values["u1"] = (0.004, 400)
    return [
        {"id": i, "result": {"cost_usd": cost, "latency_ms": ms}}
        for i, (cost, ms) in values.items()
    ]


def load_jsonl(name):
    with open(HERE / name, encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


NA = "—"
# metric -> texts for (overall, single, trap, multi, unanswerable) of the fake set
EXPECTED_TEXT = {
    "questions": ("4", "1", "1", "1", "1"),
    "hit_page": ("0.667 (2/3)", "1.000 (1/1)", "1.000 (1/1)", "0.000 (0/1)", NA),
    "hit_section": ("0.333 (1/3)", "1.000 (1/1)", "0.000 (0/1)", "0.000 (0/1)", NA),
    "all_sections": ("0.000 (0/1)", NA, NA, "0.000 (0/1)", NA),
    "correctness": ("0.500 (3)", "1.000 (1)", "0.500 (1)", "0.000 (1)", NA),
    "correctness_labels": ("1 / 1 / 1", "1 / 0 / 0", "0 / 1 / 0", "0 / 0 / 1", NA),
    "refusal_correct": ("1.000 (1/1)", NA, NA, NA, "1.000 (1/1)"),
    "refusal_labels_unanswerable": ("1 / 0 / 0", NA, NA, NA, "1 / 0 / 0"),
    "refusal_false": ("0.333 (1/3)", "0.000 (0/1)", "1.000 (1/1)", "0.000 (0/1)", NA),
    "wrong_region": ("1.000 (1/1)", NA, "1.000 (1/1)", NA, NA),
    "other_region_sources": ("2.000 (1)", NA, "2.000 (1)", NA, NA),
    "faithfulness": ("0.750 (2)", "0.500 (1)", "none judged", "1.000 (1)", NA),
    "faithfulness_no_value": ("1 no statements", "0", "1 no statements", "0", NA),
    "cited_answers": ("0.667 (2/3)", "1.000 (1/1)", "0.000 (0/1)", "1.000 (1/1)", NA),
    "supported_citations": (
        "0.667 (2/3)",
        "0.500 (1/2)",
        "none judged",
        "1.000 (1/1)",
        NA,
    ),
    "cost_mean": ("$0.002500", "$0.001000", "$0.002000", "$0.003000", "$0.004000"),
    "latency_p50": ("250", "100", "300", "200", "400"),
    "latency_p95": ("385", "100", "300", "200", "400"),
    "first_text_p50": ("not measured",) * 5,
    "first_text_p95": ("not measured",) * 5,
}


def test_each_metric_text_on_fake_set():
    """T-table-01: each metric of section 2, in its order, gives the exact cell
    text in each group, with `—` (not applicable) and `none judged`."""
    table = build_table(fake_scores(), fake_outputs())
    assert list(table) == list(EXPECTED_TEXT)
    for key, texts in EXPECTED_TEXT.items():
        assert list(table[key]) == list(GROUPS)
        assert tuple(table[key][g].text for g in GROUPS) == texts, key


def test_cell_fields_on_fake_set():
    """T-table-02: the Cell fields (value, part, whole, counts) of a rate, a
    mean, a count, a labels row, a percentile, `—` and `none judged`."""
    table = build_table(fake_scores(), fake_outputs())
    assert table["hit_page"]["overall"] == Cell(2 / 3, 2, 3, None, "0.667 (2/3)")
    assert table["correctness"]["overall"] == Cell(0.5, 1.5, 3, None, "0.500 (3)")
    assert table["questions"]["overall"] == Cell(4, None, 4, None, "4")
    assert table["correctness_labels"]["overall"] == Cell(
        None, None, 3, {"correct": 1, "partial": 1, "wrong": 1}, "1 / 1 / 1"
    )
    assert table["faithfulness_no_value"]["trap"] == Cell(
        None, None, 1, {"no statements": 1, "no sources": 0}, "1 no statements"
    )
    assert table["latency_p95"]["overall"] == Cell(385, None, 4, None, "385")
    assert table["hit_page"]["unanswerable"] == Cell(None, None, None, None, NA)
    assert table["faithfulness"]["trap"] == Cell(None, None, 0, None, "none judged")
    assert table["supported_citations"]["trap"] == Cell(
        None, None, 0, None, "none judged"
    )
    cost = table["cost_mean"]["overall"]
    assert cost.value == pytest.approx(0.0025) and cost.whole == 4


def test_sample_run_overall_agrees_with_score_log():
    """T-table-03: the sample run gives the overall numbers of the score log
    (ARCHITECTURE.md §2.21, tests)."""
    table = build_table(
        load_jsonl("sample-scores.jsonl"), load_jsonl("sample-outputs.jsonl")
    )
    overall = {key: cells["overall"] for key, cells in table.items()}
    assert overall["questions"].value == 15
    assert overall["hit_page"].text == "1.000 (12/12)"
    assert overall["hit_section"].text == "1.000 (12/12)"
    assert overall["correctness"].text == "0.750 (12)"
    assert overall["correctness_labels"].text == "9 / 0 / 3"
    assert overall["refusal_labels_unanswerable"].text == "0 / 2 / 1"
    assert overall["wrong_region"].text == "0.000 (0/4)"
    assert overall["faithfulness"].text == "0.643 (12)"
    assert overall["cited_answers"].text == "0.000 (0/12)"
    assert overall["supported_citations"].text == "none judged"
    assert [table["questions"][g].value for g in GROUPS] == [15, 5, 4, 3, 3]


def _with_latencies(latencies):
    scores = [{**fake_scores()[3], "id": f"u{i}"} for i in range(len(latencies))]
    outputs = [
        {"id": f"u{i}", "result": {"cost_usd": 0.0, "latency_ms": ms}}
        for i, ms in enumerate(latencies)
    ]
    return build_table(scores, outputs)


@pytest.mark.parametrize(
    ("latencies", "p50", "p95"),
    [
        ([7], 7, 7),
        ([200, 100], 150, 195),  # 100 + 0.95 * 100
        (
            # the 15 latencies of the sample run; sorted index 7 = 5625;
            # p95: index 13.3 = 7344 + 0.3 * (7729 - 7344) = 7459.5 -> 7460
            [2953, 3729, 2878, 7009, 4002, 4696, 7344, 5563]
            + [5625, 4413, 6288, 7729, 5659, 6464, 6498],
            5625,
            7460,
        ),
    ],
)
def test_percentiles(latencies, p50, p95):
    """T-table-04: p50 and p95 use linear interpolation between the closest
    ranks and are rounded to whole milliseconds (1, 2 and 15 values)."""
    table = _with_latencies(latencies)
    assert table["latency_p50"]["overall"].value == p50
    assert table["latency_p95"]["overall"].value == p95
    assert table["latency_p95"]["overall"].text == str(p95)


def test_group_with_no_line():
    """T-table-05: a group with no line has 0 questions and `none judged` for
    each metric that is defined for it."""
    scores = [line for line in fake_scores() if line["kind"] != "trap"]
    outputs = [line for line in fake_outputs() if line["id"] != "t1"]
    table = build_table(scores, outputs)
    assert table["questions"]["trap"] == Cell(0, None, 0, None, "0")
    for key in ("hit_page", "wrong_region", "faithfulness", "cost_mean"):
        assert table[key]["trap"].text == "none judged", key
    assert table["wrong_region"]["overall"].text == "none judged"
    assert table["correctness_labels"]["trap"].text == "none judged"


def test_faithfulness_no_value_both_causes_and_csv_quote():
    """T-table-06: the no-value row names each cause with its count; the CSV
    puts a text with a comma in quotes (RFC 4180)."""
    scores = fake_scores()
    extra = copy.deepcopy(scores[0])
    extra["id"] = "s2"
    extra["faithfulness"] = {"value": None, "cause": "no sources"}
    outputs = fake_outputs() + [
        {"id": "s2", "result": {"cost_usd": 0.0, "latency_ms": 0}}
    ]
    table = build_table(scores + [extra], outputs)
    cell = table["faithfulness_no_value"]["overall"]
    assert cell.text == "1 no statements, 1 no sources"
    assert cell.counts == {"no statements": 1, "no sources": 1}
    lines = render_csv(table).split("\n")
    assert 'faithfulness_no_value,overall,,,4,"1 no statements, 1 no sources"' in lines


def test_csv_text():
    """T-table-07: the table CSV has the header, one row for each metric and
    group, `\\n` line ends, full-precision numbers and empty fields for None."""
    text = render_csv(build_table(fake_scores(), fake_outputs()))
    assert "\r" not in text and text.endswith("\n")
    lines = text.split("\n")[:-1]
    assert lines[0] == "metric,group,value,part,whole,text"
    assert len(lines) == 1 + len(EXPECTED_TEXT) * len(GROUPS)
    assert lines[1] == "questions,overall,4,,4,4"
    assert "hit_page,overall,0.6666666666666666,2,3,0.667 (2/3)" in lines
    assert f"hit_page,unanswerable,,,,{NA}" in lines
    assert "correctness,overall,0.5,1.5,3,0.500 (3)" in lines
    assert "correctness_labels,overall,,,3,1 / 1 / 1" in lines
    assert "faithfulness,trap,,,0,none judged" in lines
    assert "latency_p95,unanswerable,400,,1,400" in lines
    assert lines[-1] == "first_text_p95,unanswerable,,,,not measured"


def test_markdown_text():
    """T-table-08: the Markdown has the title, the run header (commit cut to 7
    characters), the group columns and one row for each metric by name."""
    text = render_markdown(
        build_table(fake_scores(), fake_outputs()), title="Baseline dev", run=RUN
    )
    lines = text.split("\n")
    assert lines[:11] == [
        "# Baseline dev",
        "",
        "- Version: `baseline`",
        "- Set: `dev`",
        "- Git commit: `6d0f592`",
        "- Started: `2026-12-03T06:09:06.347102Z`",
        "- Finished: `2026-12-03T06:10:27.200186Z`",
        "- Forced: `false`",
        "",
        "| Metric | overall | single | trap | multi | unanswerable |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    assert lines[11] == "| Questions | 4 | 1 | 1 | 1 | 1 |"
    hit_row = "| Hit@4 (page) | 0.667 (2/3) | 1.000 (1/1) | 1.000 (1/1) | 0.000 (0/1) |"
    assert lines[12] == f"{hit_row} {NA} |"
    assert lines[-4] == "| Latency p95 (ms) | 385 | 100 | 300 | 200 | 400 |"
    not_measured = " | ".join(["not measured"] * 5)
    assert lines[-2] == f"| First words p95 (ms) | {not_measured} |"
    assert lines[-1] == ""
    assert len(lines) == 11 + len(EXPECTED_TEXT) + 1


def _table_b():
    scores = fake_scores()
    scores[0]["correctness"]["label"] = "wrong"
    scores[0]["hit"]["page_hit"] = False
    scores[1]["faithfulness"] = {"value": 0.25, "cause": None}
    outputs = fake_outputs()
    outputs[0]["result"] = {"cost_usd": 0.0015, "latency_ms": 150}
    return build_table(scores, outputs)


def test_compare_deltas_of_each_type():
    """T-table-09: a delta is B minus A; a rate or a mean gives 3 signed
    decimals, cost 6, a percentile a signed whole number; no change gives
    `+0.000`."""
    comparison = compare_tables(build_table(fake_scores(), fake_outputs()), _table_b())
    rate = comparison["hit_page"]["overall"]
    assert rate.text == "-0.333" and rate.delta == pytest.approx(-1 / 3)
    assert comparison["correctness"]["single"].text == "-1.000"
    assert comparison["correctness"]["overall"].text == "-0.333"
    cost = comparison["cost_mean"]["overall"]
    assert cost.text == "+0.000125" and cost.delta == pytest.approx(0.000125)
    assert comparison["latency_p50"]["single"].text == "+50"
    assert comparison["latency_p50"]["single"].delta == 50
    assert comparison["latency_p50"]["overall"].text == "+0"
    assert comparison["hit_section"]["overall"].text == "+0.000"
    assert comparison["hit_section"]["overall"].delta == 0


def test_compare_labels_questions_and_none_judged():
    """T-table-10: a labels row, a row with `—` or `none judged` on one side
    give `—` and no delta; the questions row gives `—` as delta text."""
    comparison = compare_tables(build_table(fake_scores(), fake_outputs()), _table_b())
    labels = comparison["correctness_labels"]["overall"]
    assert (labels.delta, labels.text) == (None, NA)
    assert labels.a.text == "1 / 1 / 1" and labels.b.text == "0 / 1 / 2"
    one_side = comparison["faithfulness"]["trap"]
    assert one_side.a.text == "none judged" and one_side.b.text == "0.250 (1)"
    assert (one_side.delta, one_side.text) == (None, NA)
    na = comparison["hit_page"]["unanswerable"]
    assert (na.delta, na.text) == (None, NA)
    questions = comparison["questions"]["overall"]
    assert questions.text == NA
    assert (questions.a.text, questions.b.text) == ("4", "4")


def test_compare_different_question_count():
    """T-table-11: tables with a different `questions` count in a group are a
    TableError."""
    scores = fake_scores()[:3]
    outputs = fake_outputs()[:3]
    with pytest.raises(TableError, match=r"^table: .*'overall'"):
        compare_tables(
            build_table(fake_scores(), fake_outputs()), build_table(scores, outputs)
        )


def test_compare_markdown_and_csv_text():
    """T-table-12: the comparison Markdown has the two run headers and one row
    for each metric and group that is not `—` on both sides; the CSV has the
    same rows."""
    run_b = {**RUN, "version": "fix1", "git_commit": "abcdef0123", "forced": True}
    comparison = compare_tables(build_table(fake_scores(), fake_outputs()), _table_b())
    lines = render_compare_markdown(
        comparison, title="baseline vs fix1", run_a=RUN, run_b=run_b
    ).split("\n")
    assert lines[:10] == [
        "# baseline vs fix1",
        "",
        "| | A: baseline | B: fix1 |",
        "|---|---|---|",
        "| Version | `baseline` | `fix1` |",
        "| Set | `dev` | `dev` |",
        "| Git commit | `6d0f592` | `abcdef0` |",
        "| Started | `2026-12-03T06:09:06.347102Z` | `2026-12-03T06:09:06.347102Z` |",
        "| Finished | `2026-12-03T06:10:27.200186Z` | `2026-12-03T06:10:27.200186Z` |",
        "| Forced | `false` | `true` |",
    ]
    assert lines[10:14] == [
        "",
        "| Metric | Group | A: baseline | B: fix1 | Delta |",
        "|---|---|---:|---:|---:|",
        f"| Questions | overall | 4 | 4 | {NA} |",
    ]
    # A cell that is `—` or "not measured" on both sides has no row.
    hidden = {NA, "not measured"}
    applicable = sum(t not in hidden for texts in EXPECTED_TEXT.values() for t in texts)
    assert applicable == 66
    assert len(lines) == 13 + applicable + 1
    assert "| Hit@4 (page) | overall | 0.667 (2/3) | 0.333 (1/3) | -0.333 |" in lines
    assert f"| Faithfulness (mean) | trap | none judged | 0.250 (1) | {NA} |" in lines

    csv_lines = render_compare_csv(comparison).split("\n")
    assert csv_lines[0] == "metric,group,a_value,b_value,delta,a_text,b_text"
    assert len(csv_lines) == 1 + applicable + 1 and csv_lines[-1] == ""
    assert "questions,overall,4,4,0,4,4" in csv_lines
    assert "latency_p50,single,100,150,50,100,150" in csv_lines
    assert "correctness_labels,overall,,,,1 / 1 / 1,0 / 1 / 2" in csv_lines
    assert "faithfulness,trap,,0.25,,none judged,0.250 (1)" in csv_lines


def test_compare_same_run_gives_zero_deltas():
    """T-table-13: a run compared with itself gives delta 0 for each cell with a
    number on both sides (the "Done when" of the card on dev)."""
    table = build_table(
        load_jsonl("sample-scores.jsonl"), load_jsonl("sample-outputs.jsonl")
    )
    comparison = compare_tables(table, table)
    deltas = [d for cells in comparison.values() for d in cells.values()]
    numbers = [d for d in deltas if d.delta is not None]
    assert numbers and all(d.delta == 0 for d in numbers)
    assert all(d.text in {"+0.000", "+0.000000", "+0", NA} for d in deltas)


# --- errors (ARCHITECTURE.md §2.21, errors) ------------------------------------


def _set(index, key, value):
    def change(scores, outputs):
        scores[index][key] = value

    return change


def _set_in(index, key, inner, value):
    def change(scores, outputs):
        scores[index][key][inner] = value

    return change


def _set_result(index, key, value):
    def change(scores, outputs):
        outputs[index]["result"][key] = value

    return change


def _drop_id(scores, outputs):
    del scores[0]["id"]


def _duplicate_score(scores, outputs):
    scores[1]["id"] = "s1"


def _duplicate_output(scores, outputs):
    outputs[1]["id"] = "s1"


def _no_result(scores, outputs):
    del outputs[0]["result"]


def _first_text(value):
    def change(scores, outputs):
        outputs[0]["first_text_ms"] = value

    return change


def _bad_pair_label(scores, outputs):
    scores[0]["citations"]["pairs"][0]["label"] = "maybe"


ERRORS = [
    (_drop_id, "scores line 1 has no id"),
    (_duplicate_score, "scores has the id 's1' two times"),
    (_duplicate_output, "outputs has the id 's1' two times"),
    (_set(0, "kind", "other"), "s1: unknown kind 'other'"),
    (_set(0, "answerable", False), "s1: answerable must be True"),
    (_set(0, "hit", None), "s1: hit must be an object"),
    (_set(0, "correctness", None), "s1: correctness must be an object"),
    (_set(0, "faithfulness", None), "s1: faithfulness must be an object"),
    (_set(0, "citations", None), "s1: citations must be an object"),
    (_set(3, "hit", {"page_hit": True}), "u1: hit must be null"),
    (_set(3, "citations", {"citations": 0}), "u1: citations must be null"),
    (_set(3, "refusal", None), "u1: refusal must be an object"),
    (_set(1, "region", None), "t1: region must be an object"),
    (_set(0, "region", {"label": "no_rule"}), "s1: region must be null"),
    (_set(1, "other_region_sources", None), "t1: other_region_sources must be a"),
    (_set(0, "other_region_sources", 1), "s1: other_region_sources must be null"),
    (_set_in(0, "correctness", "label", "good"), "s1: unknown correctness label"),
    (_set_in(3, "refusal", "label", "Refused"), "u1: unknown refusal label"),
    (_set_in(1, "region", "label", "right"), "t1: unknown region label"),
    (
        _set(1, "faithfulness", {"value": None, "cause": "other"}),
        "t1: unknown faithfulness cause label",
    ),
    (_bad_pair_label, "s1: unknown citation label 'maybe'"),
    (_set_in(0, "faithfulness", "value", 1.5), "s1: faithfulness value must be"),
    (_set_in(0, "faithfulness", "value", -0.1), "s1: faithfulness value must be"),
    (_set_in(0, "faithfulness", "value", "0.5"), "s1: faithfulness value must be"),
    (_set_in(0, "faithfulness", "value", True), "s1: faithfulness value must be"),
    (_set_in(0, "citations", "supported", 3), "s1: citations.supported (3) is"),
    (_set_result(0, "cost_usd", -0.001), "s1: cost_usd must be a number of 0"),
    (_set_result(0, "cost_usd", None), "s1: cost_usd must be a number of 0"),
    (_set_result(0, "latency_ms", "100"), "s1: latency_ms must be a number of 0"),
    (_set_result(0, "latency_ms", -1), "s1: latency_ms must be a number of 0"),
    (_no_result, "s1: outputs line has no result object"),
    (_first_text(-1), "s1: first_text_ms must be a number of 0"),
    (_first_text("250"), "s1: first_text_ms must be a number of 0"),
    (_first_text(250), "first_text_ms is in some outputs lines only"),
]


@pytest.mark.parametrize(("change", "cause"), ERRORS)
def test_errors(change, cause):
    """T-table-14: each input error of section 5 is a TableError with the text
    `table: <cause>`."""
    scores, outputs = fake_scores(), fake_outputs()
    change(scores, outputs)
    with pytest.raises(TableError) as error:
        build_table(scores, outputs)
    assert str(error.value).startswith(f"table: {cause}")


def test_error_ids_differ():
    """T-table-15: when the ids of scores and outputs are not the same set, the
    TableError gives the ids that differ."""
    outputs = fake_outputs()
    outputs[0]["id"] = "x9"
    with pytest.raises(TableError) as error:
        build_table(fake_scores(), outputs)
    assert str(error.value) == (
        "table: the ids of scores and outputs differ: "
        "only in scores ['s1'], only in outputs ['x9']"
    )


@pytest.mark.parametrize(
    ("scores", "outputs"), [([], fake_outputs()), (fake_scores(), []), ([], [])]
)
def test_error_no_line(scores, outputs):
    """T-table-16: no line in scores or in outputs is a TableError."""
    with pytest.raises(TableError, match=r"^table: no line$"):
        build_table(scores, outputs)


def test_inputs_not_changed():
    """T-table-17: build_table does not change the lines that it gets."""
    scores, outputs = fake_scores(), fake_outputs()
    before = copy.deepcopy((scores, outputs))
    build_table(scores, outputs)
    assert (scores, outputs) == before


def test_first_words_rows():
    """T-table-28: D-new-fixedv2-07 item C (ARCHITECTURE.md §2.21): the rows
    first_text_p50 and first_text_p95 are the percentiles of `first_text_ms` of
    the outputs lines in each group; a run with no first_text_ms gives "not
    measured" (no value, no row in a comparison); a measured run against an older
    run gives `—` as delta."""
    outputs = fake_outputs()
    for line, ms in zip(outputs, (900, 1100, 1300, 300), strict=True):
        line["first_text_ms"] = ms
    table = build_table(fake_scores(), outputs)
    assert table["first_text_p50"]["overall"] == Cell(1000, None, 4, None, "1000")
    assert table["first_text_p95"]["overall"].value == 1270  # 1100 + 0.85 * 200
    assert table["first_text_p50"]["trap"].text == "1100"
    old = build_table(fake_scores(), fake_outputs())
    not_measured = Cell(None, None, None, None, "not measured")
    assert old["first_text_p50"]["overall"] == not_measured
    delta = compare_tables(old, table)["first_text_p50"]["overall"]
    assert (delta.delta, delta.text) == (None, NA)
