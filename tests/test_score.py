import json
import logging
import shutil

import pytest

from ragdemo.eval import score
from ragdemo.eval.faithfulness import Faithfulness, FaithfulnessError
from ragdemo.eval.hit import GoldSection, Source
from ragdemo.eval.hit import score as hit_score
from ragdemo.eval.judge import JudgeError
from ragdemo.eval.questions import (
    Corpus,
    CorpusSection,
    Question,
    load_corpus,
    load_questions,
)
from ragdemo.files import REPO_ROOT

PAGE = "https://www.gov.uk/rest-breaks-work"
NI_PAGE = "https://www.nidirect.gov.uk/articles/rest-breaks"
SECTION = "Workers have the right to one uninterrupted 20 minute rest break."
NI_SECTION = "In Northern Ireland workers also get a 20 minute rest break."
GB_RULE = "GB rule: the break is 20 minutes."

EVAL_CONFIG = {
    "section_hit_min_chars": "200",
    "judge_model": "gpt-6-luna",
    "judge_effort": "medium",
    "judge_max_tokens": "2048",
    "judge_reason_max_chars": "300",
    "judge_timeout_seconds": "120",
    "faithfulness_model": "gpt-6.1-terra",
    "faithfulness_max_tokens": "4096",
}

# A word of each judge prompt (prompts/judge_<metric>.txt) that only its system text has.
PROMPT_MARKS = {
    "correctness": "<correct, partial or wrong>",
    "refusal": "<refused, hedged or answered>",
    "region": "<wrong_region, right_region or no_rule>",
    "citation": "<supported or not_supported>",
}
DEFAULT_LABELS = {
    "correctness": "correct",
    "refusal": "answered",
    "region": "no_rule",
    "citation": "supported",
}


class FakeJudge:
    """The `complete` function of the judge: it finds the metric in the system text,
    replies with the label of that metric, and records each (metric, user) call."""

    def __init__(self, labels=None):
        self.labels = {**DEFAULT_LABELS, **(labels or {})}
        self.calls = []

    def __call__(self, system, user):
        (metric,) = [m for m, mark in PROMPT_MARKS.items() if mark in system]
        self.calls.append((metric, user))
        return json.dumps({"label": self.labels[metric], "reason": f"{metric} ok"})


class FakeFaithfulness:
    """The faithfulness scorer: it gives `value` and records each (question,
    answer, contexts) call."""

    def __init__(self, value=0.75):
        self.value = value
        self.calls = []

    def __call__(self, question, answer, contexts):
        self.calls.append((question, answer, contexts))
        return Faithfulness(self.value)


def question(question_id, kind, sources, asker_region="GB", notes=""):
    return Question(
        id=question_id,
        set="dev",
        kind=kind,
        asker_region=asker_region,
        question=f"Question {question_id}?",
        gold_answer="not covered" if kind == "unanswerable" else "Gold: 20 minutes.",
        gold_sources=tuple(sources),
        answerable=kind != "unanswerable",
        notes=notes,
    )


QUESTIONS = [
    question("d-single-01", "single", [PAGE + "#breaks"]),
    question("d-multi-01", "multi", [PAGE + "#breaks", NI_PAGE + "#ni-breaks"]),
    question("d-unanswerable-01", "unanswerable", []),
    question("d-trap-01", "trap", [NI_PAGE + "#ni-breaks"], "NI", GB_RULE),
]
CORPUS = Corpus(
    sections={
        PAGE + "#breaks": CorpusSection(PAGE, "GB", SECTION),
        NI_PAGE + "#ni-breaks": CorpusSection(NI_PAGE, "NI", NI_SECTION),
    },
    page_topics={PAGE: ("rest breaks",), NI_PAGE: ("rest breaks",)},
    differing_topics=frozenset(),
)


def result(sources, answer="You get 20 minutes.", cited=()):
    return {
        "answer": answer,
        "sources": [{"url": url, "section": "", "text": text} for url, text in sources],
        "cited": list(cited),
        "refused": False,
        "tokens": 100,
        "cost_usd": 0.0001,
        "latency_ms": 900,
    }


def eval_yaml(**changes):
    values = {**EVAL_CONFIG, **changes}
    return "".join(f"{name}: {value}\n" for name, value in values.items())


def write_run(root, finished=True, ids=None, min_chars=200, sources=None, answers=None):
    (root / "config").mkdir(exist_ok=True)
    (root / "config" / "eval.yaml").write_text(
        eval_yaml(section_hit_min_chars=str(min_chars)), encoding="utf-8"
    )
    shutil.copytree(REPO_ROOT / "prompts", root / "prompts", dirs_exist_ok=True)
    folder = root / "results" / "baseline" / "dev"
    folder.mkdir(parents=True, exist_ok=True)
    record = {
        "version": "baseline",
        "set": "dev",
        "git_commit": "abc",
        "changed_files": [],
        "config_sha256": "c",
        "questions_sha256": "q",
        "started_at": "2026-12-03T06:00:00Z",
        "finished_at": "2026-12-03T06:01:00Z" if finished else None,
        "forced": False,
    }
    (folder / "run.json").write_text(json.dumps(record), encoding="utf-8")
    sources = {
        "d-single-01": [(PAGE, "Intro. " + SECTION)],
        "d-multi-01": [(PAGE, SECTION), (PAGE, "Other text.")],
        "d-unanswerable-01": [(NI_PAGE, "Other text.")],
        "d-trap-01": [(NI_PAGE, NI_SECTION), (PAGE, SECTION), (PAGE + "/part", "x")],
        **(sources or {}),
    }
    regions = {q.id: q.asker_region for q in QUESTIONS}
    lines = [
        {
            "id": item,
            "asker_region": regions[item],
            "question": f"Question {item}?",
            "result": result(sources[item], **(answers or {}).get(item, {})),
        }
        for item in (ids or [q.id for q in QUESTIONS])
    ]
    (folder / "outputs.jsonl").write_text(
        "".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8"
    )
    return folder


def run(root, judge=None, faithful=None):
    fake = judge or FakeJudge()
    scorer = faithful or FakeFaithfulness()
    return score.run(
        "baseline",
        "dev",
        root=root,
        questions=lambda set_name, path: QUESTIONS,
        corpus=lambda path: CORPUS,
        judge_connector=lambda config: fake,
        faithfulness_connector=lambda config: scorer,
    )


def read_lines(folder):
    return [
        json.loads(text) for text in (folder / "scores.jsonl").read_text().splitlines()
    ]


def test_scores_file_has_the_hit_results(tmp_path):
    """T-score-01: card RAG 5.4 "Done when": hit@4 and all-sources@4 are in
    scores.jsonl, one line for each question in set order; an unanswerable question
    has no hit score (ARCHITECTURE.md §2.18)."""
    folder = write_run(tmp_path)
    summary = run(tmp_path)
    lines = read_lines(folder)
    assert [line["id"] for line in lines] == [q.id for q in QUESTIONS]
    assert lines[0]["hit"] == {
        "page_hit": True,
        "section_hit": True,
        "all_pages": True,
        "all_sections": True,
        "source_count": 1,
    }
    assert lines[1]["hit"]["section_hit"] and not lines[1]["hit"]["all_sections"]
    assert lines[2]["hit"] is None and lines[2]["answerable"] is False
    assert summary[:6] == (4, 3, 3, 3, 1, 0)


def test_run_that_is_not_complete_is_refused(tmp_path):
    """T-score-02: ARCHITECTURE.md §2.18: only a complete run is scored."""
    write_run(tmp_path, finished=False)
    with pytest.raises(score.ScoreError, match="score: .*not complete"):
        run(tmp_path)


def test_outputs_must_hold_each_question_of_the_set(tmp_path):
    """T-score-03: ARCHITECTURE.md §2.18: outputs.jsonl must have exactly the ids
    of the set; the error names the missing ids."""
    write_run(tmp_path, ids=["d-single-01", "d-unanswerable-01"])
    with pytest.raises(
        score.ScoreError, match="missing: \\['d-multi-01', 'd-trap-01'\\]"
    ):
        run(tmp_path)


def test_missing_outputs_file_fails_loudly(tmp_path):
    """T-score-07: RULES.md §7, ARCHITECTURE.md §2.18: a complete run record without
    outputs.jsonl raises ScoreError with the file name and the cause."""
    folder = write_run(tmp_path)
    (folder / "outputs.jsonl").unlink()
    with pytest.raises(
        score.ScoreError, match="score: .*outputs.jsonl: file not found"
    ):
        run(tmp_path)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (eval_yaml(section_hit_min_chars="0"), "greater than 0"),
        (eval_yaml() + "extra: 1\n", "extra"),
        (eval_yaml(section_hit_min_chars="'200'"), "section_hit_min_chars"),
        (eval_yaml(judge_effort="none"), "judge_effort"),
        (eval_yaml(judge_reason_max_chars="0"), "judge_reason_max_chars"),
        (eval_yaml(judge_timeout_seconds="0"), "judge_timeout_seconds"),
        (eval_yaml().replace("judge_model: gpt-6-luna\n", ""), "judge_model"),
        (eval_yaml(faithfulness_max_tokens="0"), "faithfulness_max_tokens"),
        (eval_yaml(faithfulness_model='""'), "faithfulness_model"),
    ],
)
def test_wrong_eval_config_fails_loudly(tmp_path, text, message):
    """T-score-04: RULES.md §7, ARCHITECTURE.md §5.4: a wrong config/eval.yaml
    (also a wrong or missing judge setting) raises ScoreError with the file name
    and the cause."""
    write_run(tmp_path)
    (tmp_path / "config" / "eval.yaml").write_text(text, encoding="utf-8")
    with pytest.raises(score.ScoreError, match=f"score: config/eval.yaml: .*{message}"):
        run(tmp_path)


def test_gold_source_must_be_in_the_corpus(tmp_path):
    """T-score-05: ARCHITECTURE.md §2.18: a gold source that is not in the corpus
    stops the score with the question id."""
    write_run(tmp_path)
    broken = Corpus({}, CORPUS.page_topics, CORPUS.differing_topics)
    with pytest.raises(score.ScoreError, match="score: d-single-01: gold source"):
        score.run(
            "baseline",
            "dev",
            root=tmp_path,
            questions=lambda set_name, path: QUESTIONS,
            corpus=lambda path: broken,
            judge_connector=lambda config: FakeJudge(),
            faithfulness_connector=lambda config: FakeFaithfulness(),
        )


@pytest.mark.parametrize("arguments", [[], ["baseline"], ["baseline", "train"]])
def test_wrong_arguments_print_the_usage(arguments, capsys):
    """T-score-06: ARCHITECTURE.md §2.18: wrong arguments give exit code 2 and the
    usage, before any file is read."""
    assert score.main(arguments) == 2
    assert "usage:" in capsys.readouterr().err


def test_dev_gold_sources_resolve_in_corpus_v1():
    """T-hit-11: integration contract test (RULES.md §6 step 4, ARCHITECTURE.md
    §2.17): each gold source of the dev set is a section of corpus-v1 with its page
    URL and text, and a source with that page and text is a page and section hit."""
    corpus = load_corpus(REPO_ROOT)
    for item in load_questions("dev", root=REPO_ROOT):
        for source in item.gold_sources:
            section = corpus.sections[source]
            gold = GoldSection(source, section.page_url, section.text)
            assert source.startswith(section.page_url)
            result = hit_score(
                [Source(section.page_url, "", section.text)], [gold], 200
            )
            assert result.page_hit and result.section_hit


def test_judge_keys_for_each_kind(tmp_path):
    """T-score-08: cards RAG 5.2, 5.6, 5.7, ARCHITECTURE.md §2.18: each line has
    `refusal`; `correctness` only for an answerable question; `region` only for a
    trap question; a metric that does not apply is null. One judge call for each
    label."""
    folder = write_run(tmp_path)
    judge = FakeJudge()
    run(tmp_path, judge)
    lines = {line["id"]: line for line in read_lines(folder)}
    refusal = {"label": "answered", "reason": "refusal ok"}
    assert all(line["refusal"] == refusal for line in lines.values())
    assert lines["d-single-01"]["correctness"] == {
        "label": "correct",
        "reason": "correctness ok",
    }
    assert lines["d-unanswerable-01"]["correctness"] is None
    assert lines["d-trap-01"]["region"] == {"label": "no_rule", "reason": "region ok"}
    assert [lines[i]["region"] for i in ("d-single-01", "d-multi-01")] == [None, None]
    metrics = [metric for metric, _ in judge.calls]
    assert (metrics.count("refusal"), metrics.count("correctness")) == (4, 3)
    assert metrics.count("region") == 1


def test_judge_gets_the_question_fields(tmp_path):
    """T-score-09: ARCHITECTURE.md §2.19: the judge user text has the question, the
    answer, the gold answer and the asker region (correctness), and the trap rule of
    the other region from `notes` (region)."""
    write_run(tmp_path)
    judge = FakeJudge()
    run(tmp_path, judge)
    users = {metric: user for metric, user in judge.calls if "d-trap-01" in user}
    for metric in ("correctness", "refusal", "region"):
        assert "Question d-trap-01?" in users[metric]
        assert "You get 20 minutes." in users[metric]
    assert "Gold: 20 minutes." in users["correctness"]
    assert "Asker's region: NI" in users["correctness"]
    assert GB_RULE in users["region"] and "Asker's region: NI" in users["region"]


def test_other_region_sources_of_a_trap_question(tmp_path):
    """T-score-10: card RAG 5.7: a trap line counts the sources on a page of the
    other region (a guide part counts as its page); no judge call; null for a
    question that is not a trap."""
    folder = write_run(tmp_path)
    summary = run(tmp_path)
    lines = {line["id"]: line for line in read_lines(folder)}
    assert lines["d-trap-01"]["other_region_sources"] == 2
    assert lines["d-single-01"]["other_region_sources"] is None
    assert summary.other_region_sources == 2


def test_summary_counts_the_judge_labels(tmp_path):
    """T-score-11: cards RAG 5.2, 5.6, 5.7: the summary gives the count of each
    label: correctness, refusal on unanswerable questions (correct refusals),
    refusal on answerable questions (false refusals), region on trap questions."""
    write_run(tmp_path)
    labels = {"correctness": "partial", "refusal": "hedged", "region": "wrong_region"}
    summary = run(tmp_path, FakeJudge(labels))
    assert summary.correctness == {"correct": 0, "partial": 3, "wrong": 0}
    assert summary.refusal_unanswerable == {"refused": 0, "hedged": 1, "answered": 0}
    assert summary.refusal_answerable == {"refused": 0, "hedged": 3, "answered": 0}
    assert summary.region == {"wrong_region": 1, "right_region": 0, "no_rule": 0}


def test_wrong_judge_reply_stops_the_score(tmp_path):
    """T-score-12: RULES.md §7, ARCHITECTURE.md §2.19: a judge reply that breaks the
    reply format stops the score with the question id and the judge error; no
    scores.jsonl is written."""
    folder = write_run(tmp_path)
    with pytest.raises(score.ScoreError, match="score: d-single-01: judge: refusal: "):
        run(tmp_path, lambda system, user: "not json")
    assert not (folder / "scores.jsonl").exists()


def test_missing_judge_prompt_stops_the_score(tmp_path):
    """T-score-13: RULES.md §7: a missing prompts/judge_<metric>.txt stops the
    score with the file name, before a judge call."""
    write_run(tmp_path)
    (tmp_path / "prompts" / "judge_region.txt").unlink()
    judge = FakeJudge()
    with pytest.raises(
        score.ScoreError, match="score: prompts/judge_region.txt: file not found"
    ):
        run(tmp_path, judge)
    assert judge.calls == []


def test_trap_source_not_in_the_corpus_stops_the_score(tmp_path):
    """T-score-14: RULES.md §7, card RAG 5.7: a trap source that is on no page of
    the corpus stops the score with the question id and the URL."""
    write_run(tmp_path, sources={"d-trap-01": [("https://example.org/x", "x")]})
    with pytest.raises(score.ScoreError, match="score: d-trap-01: source https://"):
        run(tmp_path)


def test_judge_error_class_is_kept_in_the_cause(tmp_path):
    """T-score-15: ARCHITECTURE.md §2.18: the ScoreError of a wrong judge reply has
    the JudgeError as its cause, so the traceback shows the judge text."""
    write_run(tmp_path)
    with pytest.raises(score.ScoreError) as raised:
        run(tmp_path, lambda system, user: "[]")
    assert isinstance(raised.value.__cause__, JudgeError)


def test_dev_questions_fit_the_judge_contract():
    """T-judge-21: integration contract test (RULES.md §6 step 4, ARCHITECTURE.md
    §2.19): with config/eval.yaml and the three files of prompts/, each question of
    the dev set gives the judge inputs that the judge core accepts, and the judge
    metrics of its kind (refusal for each; correctness if answerable; region if a
    trap, with its notes)."""
    config = score.load_eval_config(REPO_ROOT)
    prompts = score.load_judge_prompts(REPO_ROOT)
    for item in load_questions("dev", root=REPO_ROOT):
        judge = FakeJudge()
        line = score.judge_question(
            item, {"answer": "You get 20 minutes."}, judge, prompts, config
        )
        metrics = sorted(metric for metric, _ in judge.calls)
        expected = ["refusal"]
        expected += ["correctness"] if item.answerable else []
        expected += ["region"] if item.kind == "trap" else []
        assert metrics == sorted(expected)
        assert line["refusal"]["label"] == "answered"
        if item.kind == "trap":
            (region_user,) = [
                user for metric, user in judge.calls if metric == "region"
            ]
            assert item.notes in region_user


def test_log_gives_mean_correctness_and_wrong_region_rate(tmp_path, caplog):
    """T-score-16: card RAG 5.2, card RAG 5.7, ARCHITECTURE.md §2.18: the judge log
    line gives the mean correctness and the wrong-region rate (wrong_region divided
    by the judged trap questions)."""
    write_run(tmp_path)
    labels = {"correctness": "partial", "region": "wrong_region"}
    with caplog.at_level(logging.INFO, logger="ragdemo.eval.score"):
        run(tmp_path, FakeJudge(labels))
    assert "(mean 0.500)" in caplog.text
    assert "(wrong-region rate 1.000)" in caplog.text


def test_log_says_none_judged(tmp_path, caplog):
    """T-score-17: RULES.md §7 (no silent value): with no answerable question and no
    trap question, the log says "none judged", not a mean or a rate of 0."""
    write_run(tmp_path, ids=["d-unanswerable-01"])
    with caplog.at_level(logging.INFO, logger="ragdemo.eval.score"):
        score.run(
            "baseline",
            "dev",
            root=tmp_path,
            questions=lambda set_name, path: [QUESTIONS[2]],
            corpus=lambda path: CORPUS,
            judge_connector=lambda config: FakeJudge(),
            faithfulness_connector=lambda config: FakeFaithfulness(),
        )
    assert "(mean none judged)" in caplog.text
    assert "(wrong-region rate none judged)" in caplog.text


CITED_ANSWER = (
    "You get one 20 minute break [1]. In Northern Ireland it is the same [2].\n"
    "Sources: [1] [5]"
)


def test_grounding_keys_for_each_kind(tmp_path):
    """T-score-18: cards RAG 5.3, 5.5, ARCHITECTURE.md §2.20: an answerable line has
    `faithfulness` (value and cause) and `citations`; an unanswerable line has null
    for both. The faithfulness scorer gets the question, the answer and the source
    texts in source order. The baseline answer has no marker: 0 citations and no
    judge call for citations."""
    folder = write_run(tmp_path)
    judge, faithful = FakeJudge(), FakeFaithfulness(0.5)
    run(tmp_path, judge, faithful)
    lines = {line["id"]: line for line in read_lines(folder)}
    assert lines["d-single-01"]["faithfulness"] == {"value": 0.5, "cause": None}
    assert lines["d-single-01"]["citations"] == {
        "citations": 0,
        "supported": 0,
        "pairs": [],
    }
    assert lines["d-unanswerable-01"]["faithfulness"] is None
    assert lines["d-unanswerable-01"]["citations"] is None
    assert len(faithful.calls) == 3
    assert faithful.calls[0] == (
        "Question d-single-01?",
        "You get 20 minutes.",
        ["Intro. " + SECTION],
    )
    assert [metric for metric, _ in judge.calls].count("citation") == 0


def test_citations_are_parsed_and_judged(tmp_path):
    """T-score-19: card RAG 5.5, ARCHITECTURE.md §2.20: each (claim, number) pair is
    judged with the passage of its source; a number that is not in the source list
    is not_supported with no judge call; a line `Sources: [1] [5]` gives its numbers
    to the sentence before it."""
    answers = {
        "d-trap-01": {
            "answer": CITED_ANSWER,
            "cited": [NI_PAGE, PAGE],
        }
    }
    folder = write_run(tmp_path, answers=answers)
    judge = FakeJudge({"citation": "not_supported"})
    summary = run(tmp_path, judge)
    citations = {line["id"]: line for line in read_lines(folder)}["d-trap-01"][
        "citations"
    ]
    claims = [(pair["number"], pair["claim"]) for pair in citations["pairs"]]
    assert claims == [
        (1, "You get one 20 minute break."),
        (2, "In Northern Ireland it is the same."),
        (1, "In Northern Ireland it is the same."),
        (5, "In Northern Ireland it is the same."),
    ]
    assert citations["citations"] == 4 and citations["supported"] == 0
    out_of_list = citations["pairs"][3]
    assert (out_of_list["url"], out_of_list["label"]) == (None, "not_supported")
    users = [user for metric, user in judge.calls if metric == "citation"]
    assert len(users) == 3
    assert NI_SECTION in users[0] and SECTION in users[1]
    assert (summary.cited_answers, summary.citations) == (1, 4)
    assert summary.supported_citations == 0


def test_cited_list_that_differs_stops_the_score(tmp_path):
    """T-score-20: RULES.md §7, ARCHITECTURE.md §2.20: markers that do not match the
    `cited` list stop the score with the question id; no scores.jsonl."""
    answers = {"d-trap-01": {"answer": CITED_ANSWER, "cited": [PAGE, NI_PAGE]}}
    folder = write_run(tmp_path, answers=answers)
    with pytest.raises(score.ScoreError, match="score: d-trap-01: citations: "):
        run(tmp_path)
    assert not (folder / "scores.jsonl").exists()


def test_no_value_has_a_cause(tmp_path):
    """T-score-21: RULES.md §7 (no silent value), ARCHITECTURE.md §2.20: an answer
    with no statement gives value null with the cause "no statements"; an answer
    with no source gives "no sources" and no faithfulness call; the summary counts
    each cause."""
    folder = write_run(tmp_path, sources={"d-multi-01": []})
    faithful = FakeFaithfulness(None)
    summary = run(tmp_path, faithful=faithful)
    lines = {line["id"]: line for line in read_lines(folder)}
    assert lines["d-single-01"]["faithfulness"] == {
        "value": None,
        "cause": "no statements",
    }
    assert lines["d-multi-01"]["faithfulness"] == {
        "value": None,
        "cause": "no sources",
    }
    assert len(faithful.calls) == 2
    assert summary.faithfulness_scored == 0
    assert summary.faithfulness_none == {"no statements": 2, "no sources": 1}


def test_faithfulness_error_stops_the_score(tmp_path):
    """T-score-22: RULES.md §7: a FaithfulnessError stops the score with the
    question id and keeps the error as the cause."""
    write_run(tmp_path)

    def failing(question, answer, contexts):
        raise FaithfulnessError("faithfulness: the reply is not complete")

    with pytest.raises(
        score.ScoreError, match="score: d-single-01: faithfulness: "
    ) as raised:
        run(tmp_path, faithful=failing)
    assert isinstance(raised.value.__cause__, FaithfulnessError)


def test_log_gives_the_grounding_numbers(tmp_path, caplog):
    """T-score-23: cards RAG 5.3, 5.5, ARCHITECTURE.md §2.20: the grounding log line
    gives the mean faithfulness, the answers with a citation of the answerable
    answers, and the supported citations ("none judged" when there is none)."""
    write_run(tmp_path)
    with caplog.at_level(logging.INFO, logger="ragdemo.eval.score"):
        run(tmp_path, faithful=FakeFaithfulness(0.5))
    assert "faithfulness mean 0.500 of 3 answers" in caplog.text
    assert "answers with a citation 0 of 3" in caplog.text
    assert "supported citations none judged (0 of 0)" in caplog.text


def test_dev_questions_fit_the_grounding_contract():
    """T-score-24: integration contract test (RULES.md §6 step 4, ARCHITECTURE.md
    §2.20): with config/eval.yaml and the prompt files of prompts/, each dev
    question gives inputs that the faithfulness scorer and the citation judge
    accept: an answerable question gets both metrics, an unanswerable question
    gets neither."""
    config = score.load_eval_config(REPO_ROOT)
    prompts = score.load_judge_prompts(REPO_ROOT)
    assert config.faithfulness_max_tokens > 0
    for item in load_questions("dev", root=REPO_ROOT):
        judge, faithful = FakeJudge(), FakeFaithfulness()
        url = "https://www.gov.uk/rest-breaks-work"
        answer = {
            "answer": "You get one 20 minute break [1].",
            "sources": [{"url": url, "section": "", "text": SECTION}],
            "cited": [url],
        }
        line = score.grounding_question(
            item, answer, score.Judge(judge, prompts, faithful), config
        )
        if item.answerable:
            assert line["faithfulness"] == {"value": 0.75, "cause": None}
            assert line["citations"]["supported"] == 1
            assert [metric for metric, _ in judge.calls] == ["citation"]
        else:
            assert line == {"faithfulness": None, "citations": None}
            assert judge.calls == []


def test_cited_url_without_a_marker_is_not_an_answer_with_a_citation(tmp_path):
    """T-score-25: card RAG 5.5 ("share of answers with >= 1 citation"), ARCHITECTURE.md
    §2.20: an answer with no marker, whose `cited` list has a URL that is not in the
    sources, has one not_supported citation (number 0, no judge call) and does not
    count as an answer with a citation."""
    answers = {"d-single-01": {"cited": ["https://www.gov.uk/other-page"]}}
    folder = write_run(tmp_path, answers=answers)
    judge = FakeJudge()
    summary = run(tmp_path, judge)
    line = {line["id"]: line for line in read_lines(folder)}["d-single-01"]
    (pair,) = line["citations"]["pairs"]
    assert (pair["number"], pair["label"]) == (0, "not_supported")
    assert [metric for metric, _ in judge.calls].count("citation") == 0
    assert (summary.cited_answers, summary.citations) == (0, 1)
