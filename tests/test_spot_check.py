"""Tests of the spot-check sample (card RAG 3.7, ARCHITECTURE.md §2.9)."""

from __future__ import annotations

import pytest

from ragdemo.eval import spot_check
from ragdemo.eval.questions import Question, QuestionsError
from ragdemo.eval.spot_check import (
    SpotCheckError,
    load_config,
    main,
    report,
    sample,
)
from ragdemo.files import REPO_ROOT


def make_question(number: int, kind: str = "single") -> Question:
    return Question(
        id=f"t-{kind}-{number:02d}",
        set="test",
        kind=kind,
        asker_region="GB",
        question=f"Question {number}?",
        gold_answer=f"Answer {number}.",
        gold_sources=(f"https://www.gov.uk/page-{number}#section",),
        answerable=True,
        notes="",
    )


QUESTIONS = [make_question(number) for number in range(1, 21)]


def write_config(root, text):
    (root / "config").mkdir(exist_ok=True)
    (root / "config" / "questions.yaml").write_text(text, encoding="utf-8")


def test_same_seed_gives_same_sample():
    """T-spot-01: Spot-check contract (ARCHITECTURE.md §2.9): the same questions,
    size and seed give the same sample, in the same order."""
    first = sample(QUESTIONS, 10, 7)
    assert [question.id for question in first] == [
        question.id for question in sample(QUESTIONS, 10, 7)
    ]


def test_sample_is_size_different_questions_of_the_set():
    """T-spot-02: Spot-check contract: the sample has `size` different questions,
    each one from the set."""
    chosen = sample(QUESTIONS, 10, 7)
    assert len(chosen) == 10
    assert len({question.id for question in chosen}) == 10
    assert all(question in QUESTIONS for question in chosen)


def test_file_order_does_not_change_the_sample():
    """T-spot-03: Spot-check contract: the questions are sorted by id before the
    draw, so a different file order gives the same sample."""
    assert sample(list(reversed(QUESTIONS)), 10, 7) == sample(QUESTIONS, 10, 7)


def test_size_larger_than_the_set_is_an_error():
    """T-spot-04: Spot-check contract: a sample size larger than the set stops with
    an error that gives the module and the cause."""
    with pytest.raises(SpotCheckError, match=r"spot_check: .*21 is larger.*20"):
        sample(QUESTIONS, 21, 7)


def test_config_values_and_errors(tmp_path):
    """T-spot-05: Parameters (RULES.md §7, ARCHITECTURE.md §5.3): the real
    config/questions.yaml gives size 10 (card RAG 3.7); a missing value or an
    unknown key stops with an error."""
    config = load_config(REPO_ROOT)
    assert config.spot_check_size == 10
    assert isinstance(config.spot_check_seed, int)
    write_config(tmp_path, "spot_check_size: 10\n")
    with pytest.raises(SpotCheckError, match="spot_check: config/questions.yaml"):
        load_config(tmp_path)
    write_config(
        tmp_path, "spot_check_size: 10\nspot_check_seed: 1\nspot_check_extra: 2\n"
    )
    with pytest.raises(SpotCheckError, match="spot_check_extra"):
        load_config(tmp_path)


def test_report_gives_each_field_to_check():
    """T-spot-06: Spot-check contract: the report gives, for each question, its id,
    kind, asker, question, gold answer, each gold source and the notes."""
    trap = make_question(3, kind="trap").model_copy(update={"notes": "NI rule: other."})
    lines = report([trap])
    text = "\n".join(lines)
    assert lines[0] == "1. t-trap-03 (trap, asker GB)"
    for expected in (
        "question: Question 3?",
        "gold answer: Answer 3.",
        "gold source: https://www.gov.uk/page-3#section",
        "notes: NI rule: other.",
    ):
        assert expected in text


def test_command_prints_the_sample_and_logs_the_parameters(
    tmp_path, monkeypatch, capsys, caplog
):
    """T-spot-07: Spot-check command: it logs the parameters, reads the test set
    and prints the report of the sample; exit code 0."""
    write_config(tmp_path, "spot_check_size: 2\nspot_check_seed: 7\n")
    monkeypatch.setattr(spot_check, "load_questions", lambda set_name, root: QUESTIONS)
    caplog.set_level("INFO")
    assert main([], root=tmp_path) == 0
    printed = capsys.readouterr().out.splitlines()
    expected = report(sample(QUESTIONS, 2, 7))
    assert printed == expected
    assert "spot_check_size=2, spot_check_seed=7" in caplog.text


def test_command_errors(tmp_path, monkeypatch, capsys, caplog):
    """T-spot-08: Spot-check command: an argument gives exit code 2; a test set that
    is not correct gives exit code 1 and a log line with the module and the cause."""
    assert main(["--all"], root=tmp_path) == 2
    assert "usage:" in capsys.readouterr().err
    write_config(tmp_path, "spot_check_size: 2\nspot_check_seed: 7\n")

    def broken(set_name, root):
        raise QuestionsError("questions: questions/test.jsonl: file not found")

    monkeypatch.setattr(spot_check, "load_questions", broken)
    assert main([], root=tmp_path) == 1
    assert "spot_check: questions: questions/test.jsonl: file not found" in caplog.text
