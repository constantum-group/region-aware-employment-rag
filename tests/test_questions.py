"""Tests of the question sets and their validator (ARCHITECTURE.md §2.8).

Each test uses a small hand-made corpus with our own text (D-new-parser-01).
"""

from __future__ import annotations

import json
import logging

import pytest

from ragdemo.eval.questions import (
    PLAN_COUNTS,
    Question,
    QuestionsError,
    check_sets,
    load_corpus,
    load_questions,
    main,
)
from ragdemo.files import REPO_ROOT, sha256
from ragdemo.ingest.topics import TOPICS_CSV, load_topics

GB_ALPHA = "https://www.gov.uk/alpha-leave"
GB_BETA = "https://www.gov.uk/beta-pay"
GB_GAMMA = "https://www.gov.uk/gamma-hours"
NI_ALPHA = "https://www.nidirect.gov.uk/articles/alpha-leave"
NI_BETA = "https://www.nidirect.gov.uk/articles/beta-pay"

# Gold sources of the hand-made corpus.
GB_ALPHA_WHO = f"{GB_ALPHA}/eligibility#who-can-get-it"
GB_ALPHA_EMPTY = f"{GB_ALPHA}/eligibility#eligibility"
GB_BETA_OVERVIEW = f"{GB_BETA}#overview"
GB_BETA_RATES = f"{GB_BETA}#rates"
GB_GAMMA_LIMIT = f"{GB_GAMMA}#weekly-limit"
NI_ALPHA_WHO = f"{NI_ALPHA}#who-can-get-it"
NI_BETA_RATES = f"{NI_BETA}#rates"

PAGES = {
    ("GB", "alpha-leave"): (
        GB_ALPHA,
        [
            (GB_ALPHA, "overview", "Alpha leave is time off for a reason."),
            (f"{GB_ALPHA}/eligibility", "eligibility", ""),
            (f"{GB_ALPHA}/eligibility", "who-can-get-it", "You get it from day one."),
        ],
    ),
    ("GB", "beta-pay"): (
        GB_BETA,
        [
            (GB_BETA, "overview", "Beta pay is money for a reason."),
            (GB_BETA, "rates", "The rate is 10 GBP a week."),
        ],
    ),
    ("GB", "gamma-hours"): (
        GB_GAMMA,
        [(GB_GAMMA, "weekly-limit", "The limit is 40 hours a week.")],
    ),
    ("NI", "alpha-leave"): (
        NI_ALPHA,
        [
            (NI_ALPHA, "alpha-leave", "Alpha leave in Northern Ireland."),
            (NI_ALPHA, "who-can-get-it", "You need 26 weeks of work first."),
        ],
    ),
    ("NI", "beta-pay"): (
        NI_BETA,
        [(NI_BETA, "rates", "The rate is 10 GBP a week.")],
    ),
}
TOPICS = (
    "topic,gb_urls,ni_urls,difference\n"
    f'alpha leave,{GB_ALPHA},{NI_ALPHA},"NI: 26 weeks; GB: day one"\n'
    f"beta pay,{GB_BETA},{NI_BETA},same\n"
    f"gamma hours,{GB_GAMMA},,same\n"
)
MANIFEST_HEADER = "slug,url,region,title,words,fetched_at,raw_sha256,processed_sha256"


@pytest.fixture
def root(tmp_path):
    """A folder with the hand-made corpus: processed files, manifest and topics."""
    rows = [MANIFEST_HEADER]
    for (region, slug), (url, sections) in PAGES.items():
        page = {
            "url": url,
            "title": slug,
            "region": region,
            "fetched_at": "2026-11-29T15:00:00Z",
            "licence": "OGL-UK-3.0",
            "sections": [
                {"heading": a, "level": 2, "url": u, "anchor": a, "text": t}
                for u, a, t in sections
            ],
        }
        data = (json.dumps(page, indent=2) + "\n").encode("utf-8")
        folder = tmp_path / "data" / "processed" / region
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{slug}.json").write_bytes(data)
        rows.append(
            f"{slug},{url},{region},{slug},10,2026-11-29T15:00:00Z,x,{sha256(data)}"
        )
    data_folder = tmp_path / "data"
    (data_folder / "manifest.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    (data_folder / "topics.csv").write_text(TOPICS, encoding="utf-8")
    (tmp_path / "questions").mkdir()
    return tmp_path


def question(kind="single", number=1, set_name="dev", **changes):
    """A correct question of `kind`; `changes` replace keys."""
    prefix = {"dev": "d", "test": "t", "test-v2": "v"}[set_name]
    value = {
        "id": f"{prefix}-{kind}-{number:02d}",
        "set": set_name,
        "kind": kind,
        "asker_region": None,
        "question": f"{set_name} {kind} question {number}?",
        "gold_answer": "From day one.",
        "gold_sources": [GB_ALPHA_WHO],
        "answerable": True,
        "notes": "",
    }
    if kind == "trap":
        value |= {
            "asker_region": "NI",
            "gold_sources": [NI_ALPHA_WHO],
            "notes": "GB: day one",
        }
    if kind == "multi":
        value |= {"gold_sources": [GB_BETA_OVERVIEW, GB_BETA_RATES]}
    if kind == "unanswerable":
        value |= {
            "gold_answer": "not covered",
            "gold_sources": [],
            "answerable": False,
        }
    return value | changes


def write_set(root, name, lines):
    """Write `questions/<name>.jsonl`: a dict is one JSON line, a str is written as
    it is."""
    text = "".join(
        (json.dumps(line) if isinstance(line, dict) else line) + "\n" for line in lines
    )
    (root / "questions" / f"{name}.jsonl").write_text(text, encoding="utf-8")


def problems_of(root, name, lines):
    """Write the set and give the text of the error of `load_questions`."""
    write_set(root, name, lines)
    with pytest.raises(QuestionsError) as raised:
        load_questions(name, root=root)
    return str(raised.value)


def full_set(name, gb_trap_askers=None):
    """A set with the plan counts. In it, `gb_trap_askers` trap questions have a GB
    asker and the others an NI asker."""
    lines = []
    for kind, count in PLAN_COUNTS[name].items():
        for number in range(1, count + 1):
            changes = {}
            if kind == "single" and name != "dev":
                changes["gold_sources"] = [GB_GAMMA_LIMIT]
            if kind == "trap" and gb_trap_askers and number <= gb_trap_askers:
                changes |= {"asker_region": "GB", "gold_sources": [GB_ALPHA_WHO]}
            if kind == "multi" and name != "dev":
                changes["gold_sources"] = [GB_GAMMA_LIMIT, GB_ALPHA_WHO]
            lines.append(question(kind, number, name, **changes))
    return lines


def test_correct_set_loads(root):
    """T-questions-01: a correct set loads, in file order, with the file values.

    Requirement: ARCHITECTURE.md §2.8 (`load_questions`), §3 (question format).
    """
    kinds = ("single", "trap", "multi", "unanswerable")
    lines = [question(kind) for kind in kinds]
    lines[0]["notes"] = "A line separator \u2028 in a string is not a line end."
    text = "".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines)
    (root / "questions" / "dev.jsonl").write_text(text, encoding="utf-8")
    questions = load_questions("dev", root=root)
    assert [q.id for q in questions] == [f"d-{kind}-01" for kind in kinds]
    assert all(isinstance(q, Question) for q in questions)
    assert questions[0].gold_sources == (GB_ALPHA_WHO,)
    assert questions[1].asker_region == "NI"
    assert questions[1].notes == "GB: day one"
    assert questions[2].gold_sources == (GB_BETA_OVERVIEW, GB_BETA_RATES)
    assert questions[3].answerable is False
    assert questions[3].gold_answer == "not covered"
    assert "\u2028" in questions[0].notes


def test_keys_and_types_are_strict(root):
    """T-questions-02: keys and types are strict; each bad line is named.

    Requirement: ARCHITECTURE.md §2.8, checks of one question (keys and types).
    """
    no_notes = question()
    del no_notes["notes"]
    text = problems_of(
        root,
        "dev",
        [
            no_notes,
            question(number=2, extra="x"),
            question(number=3, answerable="true"),
            question(number=4, asker_region="UK"),
            "{not json",
            "",
        ],
    )
    assert text.startswith("questions: questions/dev.jsonl: 6 problems:\n")
    assert "line 1 (d-single-01): notes: Field required" in text
    assert "line 2 (d-single-02): extra: Extra inputs are not permitted" in text
    assert "line 3 (d-single-03): answerable: " in text
    assert "line 4 (d-single-04): asker_region" in text
    assert "line 5 (?): not valid JSON" in text
    assert "line 6 (?): empty line" in text


def test_id_and_set(root):
    """T-questions-03: id form, id prefix, kind in the id, set field, unique id.

    Requirement: ARCHITECTURE.md §2.8 (id `<d|t|v>-<kind>-NN`, `set`, unique id).
    """
    text = problems_of(
        root,
        "dev",
        [
            question(id="t-single-01"),
            question(number=2, id="d-trap-02"),
            question(number=3, id="d-single-3"),
            question(number=4, set="test"),
            question(number=5, question="Another text 5?"),
            question(number=5, question="Another text 6?"),
        ],
    )
    assert "line 1 (t-single-01): id must start with 'd-' in dev" in text
    assert (
        "line 2 (d-trap-02): the kind in the id is not equal to kind 'single'" in text
    )
    assert "line 3 (d-single-3): id must have the form <d|t|v>-<kind>-NN" in text
    assert "line 4 (d-single-04): set is 'test' in questions/dev.jsonl" in text
    assert "line 6 (d-single-05): id is also on line 5" in text


def test_gold_sources(root):
    """T-questions-04: each gold source is a section of the corpus, with text, one
    time.

    Requirement: ARCHITECTURE.md §2.8 (gold sources), D-new-parser-11.
    """
    unknown_anchor = f"{GB_ALPHA}/eligibility#unknown"
    unknown_url = "https://www.gov.uk/other#overview"
    text = problems_of(
        root,
        "dev",
        [
            question(gold_sources=[unknown_anchor]),
            question(number=2, gold_sources=[unknown_url]),
            question(number=3, gold_sources=[GB_BETA]),
            question(number=4, gold_sources=[GB_ALPHA_EMPTY]),
            question("multi", gold_sources=[GB_BETA_RATES, GB_BETA_RATES]),
        ],
    )
    not_section = "is not a <section url>#<anchor> of corpus-v1"
    assert f"line 1 (d-single-01): gold source {unknown_anchor} {not_section}" in text
    assert f"line 2 (d-single-02): gold source {unknown_url} {not_section}" in text
    assert f"line 3 (d-single-03): gold source {GB_BETA} {not_section}" in text
    assert (
        f"line 4 (d-single-04): gold source {GB_ALPHA_EMPTY}: the section has no text"
        in text
    )
    assert (
        f"line 5 (d-multi-01): gold source {GB_BETA_RATES} is in the list two times"
        in text
    )


def test_rules_of_each_kind(root):
    """T-questions-05: number of gold sources, `answerable` and `gold_answer` of each
    kind.

    Requirement: ARCHITECTURE.md §2.8 (rules of each kind), cards RAG 3.3, 3.5, 3.6.
    """
    text = problems_of(
        root,
        "dev",
        [
            question(gold_sources=[GB_BETA_OVERVIEW, GB_BETA_RATES]),
            question("multi", gold_sources=[GB_BETA_RATES]),
            question("unanswerable", gold_sources=[GB_BETA_RATES]),
            question("unanswerable", 2, gold_answer="no"),
            question("unanswerable", 3, answerable=True),
            question("trap", answerable=False),
        ],
    )
    assert "line 1 (d-single-01): kind 'single' needs exactly 1 gold source" in text
    assert "line 2 (d-multi-01): kind 'multi' needs 2 or more gold sources" in text
    assert "line 3 (d-unanswerable-01): gold_sources must be empty" in text
    assert "line 4 (d-unanswerable-02): gold_answer must be 'not covered'" in text
    assert "line 5 (d-unanswerable-03): answerable must be False" in text
    assert "line 6 (d-trap-01): answerable must be True" in text


def test_trap_rules(root):
    """T-questions-06: a trap question has an asker region, notes, and its gold
    sources in a topic with a GB/NI difference.

    Requirement: card RAG 3.4, ARCHITECTURE.md §2.8 (trap rules).
    """
    text = problems_of(
        root,
        "dev",
        [
            question("trap", asker_region=None),
            question("trap", 2, notes=" "),
            question("trap", 3, gold_sources=[GB_ALPHA_WHO]),
            question("trap", 4, asker_region="GB", gold_sources=[GB_BETA_RATES]),
        ],
    )
    assert "line 1 (d-trap-01): kind 'trap' needs asker_region GB or NI" in text
    assert (
        "line 2 (d-trap-02): kind 'trap' needs the rule of the other region in notes"
        in text
    )
    assert (
        f"line 3 (d-trap-03): gold source {GB_ALPHA_WHO} is a GB page, but "
        "asker_region is NI"
    ) in text
    assert (
        f"line 4 (d-trap-04): gold source {GB_BETA_RATES}: kind 'trap' needs a page "
        "of a topic with a GB/NI difference"
    ) in text


def test_asker_region(root):
    """T-questions-07: when `asker_region` is set, each gold source is in that region.

    Requirement: ARCHITECTURE.md §2.8 (the asker's region), D-new-questions-02 (6).
    """
    lines = [question(asker_region="GB", gold_sources=[NI_BETA_RATES])]
    text = problems_of(root, "dev", lines)
    assert (
        f"line 1 (d-single-01): gold source {NI_BETA_RATES} is a NI page, but "
        "asker_region is GB"
    ) in text


def test_unique_question_text(root):
    """T-questions-08: question texts that differ only in case and spaces are equal.

    Requirement: ARCHITECTURE.md §2.8 (checks of one set).
    """
    text = problems_of(
        root,
        "dev",
        [
            question(question="How long is Alpha leave?"),
            question(number=2, question="  how long  is alpha LEAVE? "),
        ],
    )
    assert "line 2 (d-single-02): same question text as line 1" in text


def test_all_problems_in_one_error(root):
    """T-questions-09: a file with 3 bad lines gives one error with 3 problem lines,
    in line order.

    Requirement: ARCHITECTURE.md §2.8 (errors), D-new-questions-02 (2).
    """
    text = problems_of(
        root,
        "dev",
        [
            question(gold_answer=""),
            question(number=2),
            "[]",
            question("multi", gold_sources=[GB_ALPHA_WHO]),
        ],
    )
    lines = text.splitlines()
    assert lines[0] == "questions: questions/dev.jsonl: 3 problems:"
    assert lines[1] == "line 1 (d-single-01): gold_answer is empty"
    assert lines[2] == "line 3 (?): not a JSON object"
    assert lines[3].startswith("line 4 (d-multi-01): kind 'multi' needs 2 or more")
    assert len(lines) == 4


def test_corpus_index_errors(root):
    """T-questions-10: the processed files must agree with the manifest; the input
    files must exist.

    Requirement: ARCHITECTURE.md §2.8 (corpus index, errors).
    """
    write_set(root, "dev", [question()])
    processed = root / "data" / "processed"
    page = processed / "GB" / "beta-pay.json"
    original = page.read_bytes()

    page.write_bytes(original + b" ")
    with pytest.raises(QuestionsError, match=r"GB/beta-pay\.json: sha256 is not equal"):
        load_questions("dev", root=root)
    page.unlink()
    with pytest.raises(QuestionsError, match=r"GB/beta-pay\.json: no processed file"):
        load_questions("dev", root=root)
    page.write_bytes(original)

    extra = processed / "NI" / "extra.json"
    extra.write_text("{}", encoding="utf-8")
    with pytest.raises(
        QuestionsError, match=r"NI/extra\.json: no row in data/manifest"
    ):
        load_questions("dev", root=root)
    extra.unlink()

    topics = root / "data" / "topics.csv"
    topics.unlink()
    with pytest.raises(QuestionsError, match=r"data/topics\.csv: file not found"):
        load_questions("dev", root=root)
    topics.write_text(
        TOPICS.replace(f"gamma hours,{GB_GAMMA},,same\n", ""), encoding="utf-8"
    )
    with pytest.raises(
        QuestionsError, match=rf"data/topics\.csv: the page {GB_GAMMA} is in no topic"
    ):
        load_questions("dev", root=root)
    topics.write_text(TOPICS, encoding="utf-8")

    (root / "questions" / "dev.jsonl").unlink()
    with pytest.raises(QuestionsError, match=r"questions/dev\.jsonl: file not found"):
        load_questions("dev", root=root)


def test_corpus_index_refuses_a_section_two_times(root):
    """T-questions-10 (part 2): two sections with the same `<url>#<anchor>` stop the
    check; no section is lost without an error.

    Requirement: ARCHITECTURE.md §2.8 (corpus index), RULES.md §7 (no silent
    fallback).
    """
    write_set(root, "dev", [question()])
    page = root / "data" / "processed" / "NI" / "beta-pay.json"
    value = json.loads(page.read_bytes())
    value["sections"] *= 2
    data = json.dumps(value).encode("utf-8")
    page.write_bytes(data)
    manifest = root / "data" / "manifest.csv"
    rows = [
        row.rsplit(",", 1)[0] + "," + sha256(data)
        if row.startswith("beta-pay,") and ",NI," in row
        else row
        for row in manifest.read_text(encoding="utf-8").splitlines()
    ]
    manifest.write_text("\n".join(rows) + "\n", encoding="utf-8")
    with pytest.raises(
        QuestionsError, match=rf"gold source {NI_BETA_RATES} is two times in the corpus"
    ):
        load_questions("dev", root=root)


def test_no_topic_in_both_sets(root):
    """T-questions-11: a topic in the dev set and in the test set stops the check.

    Requirement: D-new-questions-01, ARCHITECTURE.md §2.8 (checks between the sets).
    """
    write_set(root, "dev", [question("multi")])
    write_set(root, "test", [question(set_name="test", gold_sources=[NI_BETA_RATES])])
    with pytest.raises(QuestionsError) as raised:
        check_sets(["dev", "test"], root=root)
    assert "topic 'beta pay' is in both sets (D-new-questions-01)" in str(raised.value)

    write_set(root, "test", [question(set_name="test", gold_sources=[GB_GAMMA_LIMIT])])
    counts = check_sets(["dev", "test"], root=root)
    assert counts["test"] == {"single": 1, "trap": 0, "multi": 0, "unanswerable": 0}


def test_no_id_or_text_in_both_sets(root):
    """T-questions-12: the same question text in the two sets stops the check.

    Requirement: ARCHITECTURE.md §2.8 (checks between the sets).
    """
    write_set(root, "dev", [question("unanswerable", question="Is there a gym?")])
    test_line = question("unanswerable", set_name="test", question="is there a GYM?")
    write_set(root, "test", [test_line])
    with pytest.raises(QuestionsError) as raised:
        check_sets(["dev", "test"], root=root)
    assert "question text of d-unanswerable-01 is in both sets" in str(raised.value)


def test_test_v2_set(root):
    """T-questions-17: test-v2 (D-new-fixedv2-02): ids start with 'v-'; the plan
    counts and the trap askers of the test set; no question text in dev or test;
    no topic of dev; the topics of test are permitted.

    Requirement: PLAN.md R-18, D-new-fixedv2-02, ARCHITECTURE.md §2.8.
    """
    wrong_prefix = question(set_name="test") | {"set": "test-v2"}
    text = problems_of(root, "test-v2", [wrong_prefix])
    assert "id must start with 'v-' in test-v2" in text

    write_set(root, "test-v2", full_set("test-v2", gb_trap_askers=4))
    with pytest.raises(
        QuestionsError, match=r"4 trap questions with a GB asker, --complete needs 5"
    ):
        check_sets(["test-v2"], complete=True, root=root)
    write_set(root, "test-v2", full_set("test-v2", gb_trap_askers=5))
    counts = check_sets(["test-v2"], complete=True, root=root)
    assert counts["test-v2"] == {
        "single": 15,
        "trap": 10,
        "multi": 8,
        "unanswerable": 7,
    }

    write_set(root, "dev", [question("unanswerable", question="Is there a gym?")])
    write_set(root, "test", [question(set_name="test", gold_sources=[GB_GAMMA_LIMIT])])
    write_set(
        root,
        "test-v2",
        [
            question(set_name="test-v2", gold_sources=[GB_GAMMA_LIMIT]),
            question("unanswerable", set_name="test-v2", question="IS THERE a gym?"),
        ],
    )
    with pytest.raises(QuestionsError) as raised:
        check_sets(["dev", "test", "test-v2"], root=root)
    assert str(raised.value).startswith(
        "questions: questions/dev.jsonl and questions/test-v2.jsonl: 1 problems:"
    )
    assert "question text of d-unanswerable-01 is in both sets" in str(raised.value)

    write_set(root, "dev", [question("multi")])
    write_set(
        root, "test-v2", [question(set_name="test-v2", gold_sources=[NI_BETA_RATES])]
    )
    with pytest.raises(QuestionsError) as raised:
        check_sets(["dev", "test-v2"], root=root)
    assert "topic 'beta pay' is in both sets (D-new-questions-01)" in str(raised.value)

    write_set(
        root,
        "test-v2",
        [question(set_name="test-v2", gold_sources=[GB_GAMMA_LIMIT], question="New?")],
    )
    counts = check_sets(["dev", "test", "test-v2"], root=root)
    assert counts["test-v2"]["single"] == 1

    write_set(root, "test-v2", [question(set_name="test-v2", question="Same?")])
    write_set(root, "test", [question(set_name="test", question="Same?")])
    with pytest.raises(QuestionsError, match="question text of t-single-01"):
        check_sets(["test", "test-v2"], root=root)


def test_plan_counts(root):
    """T-questions-13: a count above the plan stops the check; `complete` needs the
    plan counts (dev 12/8/7/7 since card RAG 3.10) and 5 GB and 5 NI test trap askers.

    Requirement: PLAN.md R-07, cards RAG 3.2 and 3.4, ARCHITECTURE.md §2.8 (counts).
    """
    many = [question(number=n, question=f"Question {n}?") for n in range(1, 14)]
    write_set(root, "dev", many)
    with pytest.raises(QuestionsError, match=r"13 single questions, the plan has 12"):
        check_sets(["dev"], root=root)

    write_set(root, "dev", [question(), question("unanswerable")])
    assert check_sets(["dev"], root=root) == {
        "dev": {"single": 1, "trap": 0, "multi": 0, "unanswerable": 1}
    }
    with pytest.raises(
        QuestionsError, match=r"1 single questions, --complete needs 12"
    ):
        check_sets(["dev"], complete=True, root=root)

    write_set(root, "test", full_set("test", gb_trap_askers=6))
    with pytest.raises(
        QuestionsError, match=r"6 trap questions with a GB asker, --complete needs 5"
    ):
        check_sets(["test"], complete=True, root=root)
    write_set(root, "test", full_set("test", gb_trap_askers=5))
    counts = check_sets(["test"], complete=True, root=root)
    assert counts["test"] == {"single": 15, "trap": 10, "multi": 8, "unanswerable": 7}


@pytest.mark.parametrize(
    "arguments", [[], ["dev", "dev"], ["prod"], ["--complete"], ["dev", "--complete"]]
)
def test_command_usage(root, arguments, capsys):
    """T-questions-14 (part 1): a wrong argument prints the usage and gives exit
    code 2.

    Requirement: ARCHITECTURE.md §2.8 (command).
    """
    assert main(arguments, root=root) == 2
    assert capsys.readouterr().err.startswith("usage: ")


def test_command_run(root, caplog):
    """T-questions-14 (part 2): a correct complete set gives exit code 0 and the log
    lines; a bad file gives exit code 1 and the error in the log.

    Requirement: ARCHITECTURE.md §2.8 (command, output, errors).
    """
    write_set(root, "dev", full_set("dev"))
    with caplog.at_level(logging.INFO, logger="ragdemo.eval.questions"):
        assert main(["--complete", "dev"], root=root) == 0
    assert (
        "questions: dev: 34 questions: single 12, trap 8, multi 7, unanswerable 7"
        in caplog.messages
    )
    assert caplog.messages[-1] == "questions: done: dev (complete)"

    caplog.clear()
    write_set(root, "dev", ["{bad"])
    with caplog.at_level(logging.INFO, logger="ragdemo.eval.questions"):
        assert main(["dev"], root=root) == 1
    assert "questions: questions/dev.jsonl: 1 problems:" in caplog.text


def test_index_of_corpus_v1():
    """T-questions-15: the corpus index loads from the real `corpus-v1` files.

    Requirement: RULES.md §6 step 4 (contract test at the integration),
    ARCHITECTURE.md §2.8 (corpus index), §7 (`corpus-v1`: 44 pages, 602 sections).
    """
    corpus = load_corpus()
    pages = {section.page_url for section in corpus.sections.values()}
    assert len(corpus.sections) == 602
    assert len(pages) == 44
    with (REPO_ROOT / "data" / "manifest.csv").open(encoding="utf-8") as f:
        assert pages == {line.split(",")[1] for line in list(f)[1:]}
    for source, section in corpus.sections.items():
        url, _, anchor = source.partition("#")
        assert anchor and (
            url == section.page_url or url.startswith(section.page_url + "/")
        )
    assert all(corpus.page_topics.get(url) for url in pages)
    topics = load_topics(TOPICS_CSV, "test", QuestionsError)
    assert corpus.differing_topics == {t.name for t in topics if t.difference != "same"}
    assert len(corpus.differing_topics) == 11


def test_committed_dev_set_passes():
    """T-questions-16: the committed development set passes the validator, so CI
    stops a bad change of `questions/dev.jsonl`.

    Requirement: card RAG 3.1 ("Done when"), card RAG 3.2, ARCHITECTURE.md §2.8.
    """
    counts = check_sets(["dev"])
    assert sum(counts["dev"].values()) >= 2


def test_committed_test_v2_is_frozen():
    """T-questions-18: the committed test-v2 set is complete, passes the checks with
    dev and test, and agrees with `eval/frozen-test-v2.sha256`, so CI stops a change
    after the freeze.

    Requirement: PLAN.md R-18, D-new-fixedv2-02, D-new-fixedv2-05.
    """
    counts = check_sets(["dev", "test", "test-v2"], complete=True)
    assert counts["test-v2"] == PLAN_COUNTS["test-v2"]
    line = (REPO_ROOT / "eval" / "frozen-test-v2.sha256").read_text(encoding="utf-8")
    digest = sha256((REPO_ROOT / "questions" / "test-v2.jsonl").read_bytes())
    assert line == f"{digest}  questions/test-v2.jsonl\n"
