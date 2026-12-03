import json

import pytest

from ragdemo.eval import score
from ragdemo.eval.hit import GoldSection, Source
from ragdemo.eval.hit import score as hit_score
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


def question(question_id, kind, sources):
    return Question(
        id=question_id,
        set="dev",
        kind=kind,
        asker_region="GB",
        question=f"Question {question_id}?",
        gold_answer="not covered" if kind == "unanswerable" else "20 minutes",
        gold_sources=tuple(sources),
        answerable=kind != "unanswerable",
        notes="",
    )


QUESTIONS = [
    question("d-single-01", "single", [PAGE + "#breaks"]),
    question("d-multi-01", "multi", [PAGE + "#breaks", NI_PAGE + "#ni-breaks"]),
    question("d-unanswerable-01", "unanswerable", []),
]
CORPUS = Corpus(
    sections={
        PAGE + "#breaks": CorpusSection(PAGE, "GB", SECTION),
        NI_PAGE + "#ni-breaks": CorpusSection(NI_PAGE, "NI", NI_SECTION),
    },
    page_topics={PAGE: ("rest breaks",), NI_PAGE: ("rest breaks",)},
    differing_topics=frozenset(),
)


def result(sources):
    return {
        "answer": "You get 20 minutes.",
        "sources": [{"url": url, "section": "", "text": text} for url, text in sources],
        "cited": [],
        "refused": False,
        "tokens": 100,
        "cost_usd": 0.0001,
        "latency_ms": 900,
    }


def write_run(root, finished=True, ids=None, min_chars=200):
    (root / "config").mkdir(exist_ok=True)
    (root / "config" / "eval.yaml").write_text(
        f"section_hit_min_chars: {min_chars}\n", encoding="utf-8"
    )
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
    }
    lines = [
        {
            "id": item,
            "asker_region": "GB",
            "question": f"Question {item}?",
            "result": result(sources[item]),
        }
        for item in (ids or list(sources))
    ]
    (folder / "outputs.jsonl").write_text(
        "".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8"
    )
    return folder


def run(root):
    return score.run(
        "baseline",
        "dev",
        root=root,
        questions=lambda set_name, path: QUESTIONS,
        corpus=lambda path: CORPUS,
    )


def test_scores_file_has_the_hit_results(tmp_path):
    """T-score-01: card RAG 5.4 "Done when": hit@4 and all-sources@4 are in
    scores.jsonl, one line for each question in set order; an unanswerable question
    has no hit score (ARCHITECTURE.md §2.18)."""
    folder = write_run(tmp_path)
    summary = run(tmp_path)
    lines = [
        json.loads(text) for text in (folder / "scores.jsonl").read_text().splitlines()
    ]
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
    assert summary == score.ScoreSummary(3, 2, 2, 2, 1, 0)


def test_run_that_is_not_complete_is_refused(tmp_path):
    """T-score-02: ARCHITECTURE.md §2.18: only a complete run is scored."""
    write_run(tmp_path, finished=False)
    with pytest.raises(score.ScoreError, match="score: .*not complete"):
        run(tmp_path)


def test_outputs_must_hold_each_question_of_the_set(tmp_path):
    """T-score-03: ARCHITECTURE.md §2.18: outputs.jsonl must have exactly the ids
    of the set; the error names the missing ids."""
    write_run(tmp_path, ids=["d-single-01", "d-unanswerable-01"])
    with pytest.raises(score.ScoreError, match="missing: \\['d-multi-01'\\]"):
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
        ("section_hit_min_chars: 0\n", "greater than 0"),
        ("section_hit_min_chars: 200\nextra: 1\n", "extra"),
        ("section_hit_min_chars: '200'\n", "section_hit_min_chars"),
    ],
)
def test_wrong_eval_config_fails_loudly(tmp_path, text, message):
    """T-score-04: RULES.md §7, ARCHITECTURE.md §5.4: a wrong config/eval.yaml
    raises ScoreError with the file name and the cause."""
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
