"""Unit tests of the judge core (ARCHITECTURE.md §2.19). No model, no API call."""

import json

import pytest

from ragdemo.eval.judge import (
    CORRECTNESS_SCORE,
    JudgeError,
    Judgement,
    judge_correctness,
    judge_refusal,
    judge_region,
)
from ragdemo.files import REPO_ROOT

PROMPTS = REPO_ROOT / "prompts"

CORRECTNESS_PROMPT = (
    "SYSTEM correctness\n\nQ={question}|R={asker_region}|G={gold_answer}|A={answer}"
)
REFUSAL_PROMPT = "SYSTEM refusal\n\nQ={question}|A={answer}"
REGION_PROMPT = (
    "SYSTEM region\n\nQ={question}|R={asker_region}|O={other_region_rule}|A={answer}"
)

CORRECTNESS_INPUTS = {
    "question": "What break?",
    "asker_region": "GB",
    "gold_answer": "20 minutes.",
    "answer": "You get 20 minutes.",
}
REFUSAL_INPUTS = {"question": "Can they read my email?", "answer": "Not covered."}
REGION_INPUTS = {
    "question": "Sunday work?",
    "asker_region": "NI",
    "other_region_rule": "GB: 26 August 1994.",
    "answer": "You are protected.",
}

METRICS = {
    "correctness": (judge_correctness, CORRECTNESS_PROMPT, CORRECTNESS_INPUTS),
    "refusal": (judge_refusal, REFUSAL_PROMPT, REFUSAL_INPUTS),
    "region": (judge_region, REGION_PROMPT, REGION_INPUTS),
}
LABELS = {
    "correctness": ["correct", "partial", "wrong"],
    "refusal": ["refused", "hedged", "answered"],
    "region": ["wrong_region", "right_region", "no_rule"],
}
TEXT_INPUTS = [
    ("correctness", "question"),
    ("correctness", "gold_answer"),
    ("correctness", "answer"),
    ("refusal", "question"),
    ("refusal", "answer"),
    ("region", "question"),
    ("region", "other_region_rule"),
    ("region", "answer"),
]


class FakeComplete:
    """Returns one fixed reply and records each (system, user) call."""

    def __init__(self, reply):
        self.reply = reply
        self.calls = []

    def __call__(self, system, user):
        self.calls.append((system, user))
        return self.reply


def reply(label, reason="One line."):
    return json.dumps({"label": label, "reason": reason})


def run(metric, fake, prompt=None, **changes):
    func, default_prompt, inputs = METRICS[metric]
    kwargs = {**inputs, **changes}
    return func(fake, default_prompt if prompt is None else prompt, **kwargs)


@pytest.mark.parametrize(
    "metric,label", [(m, label) for m, labels in LABELS.items() for label in labels]
)
def test_each_label_of_each_metric(metric, label):
    """T-judge-01: each label of each metric gives Judgement(label, reason)."""
    fake = FakeComplete(reply(label, "The answer gives 20 minutes."))
    assert run(metric, fake) == Judgement(label, "The answer gives 20 minutes.")


def test_correctness_score():
    """T-judge-02: CORRECTNESS_SCORE maps correct 1.0, partial 0.5, wrong 0.0."""
    assert CORRECTNESS_SCORE == {"correct": 1.0, "partial": 0.5, "wrong": 0.0}


def test_correctness_fills_fields():
    """T-judge-03: correctness sends the first paragraph as system, filled user."""
    fake = FakeComplete(reply("correct"))
    run("correctness", fake)
    assert fake.calls == [
        (
            "SYSTEM correctness",
            "Q=What break?|R=GB|G=20 minutes.|A=You get 20 minutes.",
        )
    ]


def test_refusal_fills_fields():
    """T-judge-04: refusal sends the first paragraph as system, filled user."""
    fake = FakeComplete(reply("refused"))
    run("refusal", fake)
    assert fake.calls == [
        ("SYSTEM refusal", "Q=Can they read my email?|A=Not covered.")
    ]


def test_region_fills_fields():
    """T-judge-05: region sends the first paragraph as system, filled user."""
    fake = FakeComplete(reply("right_region"))
    run("region", fake)
    assert fake.calls == [
        (
            "SYSTEM region",
            "Q=Sunday work?|R=NI|O=GB: 26 August 1994.|A=You are protected.",
        )
    ]


@pytest.mark.parametrize("metric", ["correctness", "region"])
def test_region_none_is_not_stated(metric):
    """T-judge-06: asker_region None is shown as 'not stated' in the user text."""
    fake = FakeComplete(reply(LABELS[metric][0]))
    run(metric, fake, asker_region=None)
    assert "|R=not stated|" in fake.calls[0][1]


def test_input_text_is_not_formatted_again():
    """T-judge-07: braces in an input text go into the user text unchanged."""
    fake = FakeComplete(reply("answered"))
    run("refusal", fake, answer="Use {question} and {}.")
    assert fake.calls[0][1] == "Q=Can they read my email?|A=Use {question} and {}."


@pytest.mark.parametrize("metric", list(METRICS))
def test_complete_called_one_time(metric):
    """T-judge-08: the fake complete is called exactly one time per judgement."""
    fake = FakeComplete(reply(LABELS[metric][1]))
    run(metric, fake)
    assert len(fake.calls) == 1


class ApiFailure(Exception):
    pass


@pytest.mark.parametrize("metric", list(METRICS))
def test_complete_error_is_not_caught(metric):
    """T-judge-09: an error of complete goes to the caller unchanged."""
    error = ApiFailure("API down")

    def failing(system, user):
        raise error

    with pytest.raises(ApiFailure) as raised:
        run(metric, failing)
    assert raised.value is error


BAD_REPLIES = [
    ("not json", "correct"),
    ("code fence", '```json\n{"label": "correct", "reason": "x"}\n```'),
    ("two objects", reply("correct") + reply("correct")),
    ("text after", reply("correct") + " done"),
    ("array", '[{"label": "correct", "reason": "x"}]'),
    ("string", '"correct"'),
    ("extra key", '{"label": "correct", "reason": "x", "score": 1}'),
    ("missing reason", '{"label": "correct"}'),
    ("missing label", '{"reason": "x"}'),
    ("label of other metric", reply("refused")),
    ("label case", reply("Correct")),
    ("label not string", '{"label": 1, "reason": "x"}'),
    ("reason not string", '{"label": "correct", "reason": 5}'),
    ("reason null", '{"label": "correct", "reason": null}'),
    ("reason empty", reply("correct", "")),
    ("reason white space", reply("correct", "   ")),
    ("reason new line", reply("correct", "line one\nline two")),
    ("reason carriage return", reply("correct", "line one\rline two")),
    ("reason too long", reply("correct", "x" * 301)),
]


@pytest.mark.parametrize(
    "bad", [b for _, b in BAD_REPLIES], ids=[i for i, _ in BAD_REPLIES]
)
def test_reply_errors(bad):
    """T-judge-10: each reply that breaks the reply format is a JudgeError."""
    fake = FakeComplete(bad)
    with pytest.raises(JudgeError, match=r"^judge: correctness: "):
        run("correctness", fake)
    assert len(fake.calls) == 1


def test_reply_not_a_string():
    """T-judge-11: a reply that is not a string is a JudgeError."""
    with pytest.raises(JudgeError, match=r"^judge: refusal: reply is not a string"):
        run("refusal", FakeComplete(None))


def test_reason_at_limit_is_accepted():
    """T-judge-12: a reason of exactly 300 characters is accepted."""
    fake = FakeComplete(reply("partial", "x" * 300))
    assert run("correctness", fake) == Judgement("partial", "x" * 300)


def test_white_space_around_object_is_accepted():
    """T-judge-13: white space around the JSON object is permitted."""
    fake = FakeComplete("\n  " + reply("no_rule", "No rule.") + " \n")
    assert run("region", fake) == Judgement("no_rule", "No rule.")


def test_reason_max_chars_argument():
    """T-judge-14: judge_reason_max_chars sets the reason limit."""
    ok = FakeComplete(reply("hedged", "x" * 10))
    assert run("refusal", ok, judge_reason_max_chars=10).reason == "x" * 10
    long = FakeComplete(reply("hedged", "x" * 11))
    with pytest.raises(JudgeError, match="more than 10 characters"):
        run("refusal", long, judge_reason_max_chars=10)


def test_reply_error_gives_first_200_characters():
    """T-judge-15: a reply error text gives the first 200 characters of reply."""
    bad = "a" * 200 + "b" * 100
    with pytest.raises(JudgeError) as raised:
        run("correctness", FakeComplete(bad))
    text = str(raised.value)
    assert "a" * 200 in text
    assert "b" not in text.split("reply: ", 1)[1]


@pytest.mark.parametrize("value", ["", "   \n\t"])
@pytest.mark.parametrize("metric,field", TEXT_INPUTS)
def test_empty_input_text(metric, field, value):
    """T-judge-16: an empty or white-space input text is a JudgeError; no call."""
    fake = FakeComplete(reply(LABELS[metric][0]))
    with pytest.raises(JudgeError, match=rf"^judge: {metric}: input {field} "):
        run(metric, fake, **{field: value})
    assert fake.calls == []


@pytest.mark.parametrize("value", ["gb", "UK", "", "EN", 1])
@pytest.mark.parametrize("metric", ["correctness", "region"])
def test_bad_asker_region(metric, value):
    """T-judge-17: asker_region other than 'GB', 'NI', None is a JudgeError."""
    fake = FakeComplete(reply(LABELS[metric][0]))
    with pytest.raises(JudgeError, match=rf"^judge: {metric}: asker_region "):
        run(metric, fake, asker_region=value)
    assert fake.calls == []


BAD_PROMPTS = [
    ("no empty line", "SYSTEM\nQ={question}|A={answer}"),
    ("empty system", "\n\nQ={question}|A={answer}"),
    ("empty template", "SYSTEM\n\n  \n"),
    ("missing field", "SYSTEM\n\nQ={question}"),
    ("unknown field", "SYSTEM\n\nQ={question}|A={answer}|N={notes}"),
    ("positional field", "SYSTEM\n\nQ={question}|A={answer}|{}"),
    ("attribute field", "SYSTEM\n\nQ={question}|A={answer.upper}"),
    ("index field", "SYSTEM\n\nQ={question}|A={answer[0]}"),
    ("format spec", "SYSTEM\n\nQ={question}|A={answer:>10}"),
    ("conversion", "SYSTEM\n\nQ={question}|A={answer!r}"),
    ("unbalanced brace", "SYSTEM\n\nQ={question}|A={answer}}"),
    ("open brace", "SYSTEM\n\nQ={question}|A={answer"),
]


@pytest.mark.parametrize(
    "bad", [b for _, b in BAD_PROMPTS], ids=[i for i, _ in BAD_PROMPTS]
)
def test_prompt_errors(bad):
    """T-judge-18: a prompt that breaks the prompt form is a JudgeError; no call."""
    fake = FakeComplete(reply("answered"))
    with pytest.raises(JudgeError, match=r"^judge: refusal: prompt "):
        run("refusal", fake, prompt=bad)
    assert fake.calls == []


@pytest.mark.parametrize("metric", list(METRICS))
def test_prompt_field_of_other_metric(metric):
    """T-judge-19: each metric refuses a field that its function does not give."""
    _, prompt, _ = METRICS[metric]
    fake = FakeComplete(reply(LABELS[metric][0]))
    with pytest.raises(JudgeError, match=rf"^judge: {metric}: prompt has fields"):
        run(metric, fake, prompt=prompt + "|X={notes}")
    assert fake.calls == []


@pytest.mark.parametrize("metric", list(METRICS))
def test_prompt_files(metric):
    """T-judge-20: each prompt file has the prompt form and names its labels."""
    text = (PROMPTS / f"judge_{metric}.txt").read_text(encoding="utf-8")
    fake = FakeComplete(reply(LABELS[metric][2]))
    assert run(metric, fake, prompt=text).label == LABELS[metric][2]
    system, user = fake.calls[0]
    for label in LABELS[metric]:
        assert f"- {label}:" in system
    assert '{"label": ' in system and "code fence" in system
    for value in METRICS[metric][2].values():
        assert value in user
