"""Unit tests of the judge metric `citation` (card RAG 5.5, ARCHITECTURE.md §2.20 Part B).

T-judge-01 to T-judge-21 test the other metrics in the main project. A fake
`complete` gives fixed replies and records each call. No API call.
"""

import json

import pytest

from ragdemo.eval.judge import LABELS, JudgeError, Judgement, judge_citation
from ragdemo.files import REPO_ROOT

PROMPT_FILE = REPO_ROOT / "prompts" / "judge_citation.txt"
CLAIM = "You are entitled to one uninterrupted 20-minute rest break."
PASSAGE = "Workers have the right to one uninterrupted 20 minute rest break."
TEST_PROMPT = "SYSTEM TEXT\nline two\n\nClaim: {claim}\nPassage: {passage}\n"


class FakeComplete:
    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.calls: list[tuple[str, str]] = []

    def __call__(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        return self.reply


def reply(label: str, reason: str = "The passage states the 20 minutes.") -> str:
    return json.dumps({"label": label, "reason": reason})


@pytest.mark.parametrize("label", ["supported", "not_supported"])
def test_each_label(label):
    """T-judge-22: each label of `citation` gives Judgement(label, reason), with
    exactly one call."""
    complete = FakeComplete(reply(label))
    result = judge_citation(complete, TEST_PROMPT, claim=CLAIM, passage=PASSAGE)
    assert result == Judgement(label, "The passage states the 20 minutes.")
    assert len(complete.calls) == 1
    assert LABELS["citation"] == ("supported", "not_supported")


def test_fields_filled():
    """T-judge-23: the system text is the first paragraph; the user text has the
    claim and the passage filled, with braces kept."""
    complete = FakeComplete(reply("supported"))
    claim = "A claim with {braces}."
    judge_citation(complete, TEST_PROMPT, claim=claim, passage=PASSAGE)
    system, user = complete.calls[0]
    assert system == "SYSTEM TEXT\nline two"
    assert user == f"Claim: {claim}\nPassage: {PASSAGE}\n"


@pytest.mark.parametrize(
    "changes", [{"claim": ""}, {"claim": "  "}, {"passage": ""}, {"passage": "\n"}]
)
def test_empty_input(changes):
    """T-judge-24: an empty claim or passage is a JudgeError; no call."""
    complete = FakeComplete(reply("supported"))
    arguments = {"claim": CLAIM, "passage": PASSAGE, **changes}
    with pytest.raises(JudgeError, match=r"^judge: citation: "):
        judge_citation(complete, TEST_PROMPT, **arguments)
    assert complete.calls == []


@pytest.mark.parametrize(
    "bad_reply",
    [
        reply("correct"),
        reply("Supported"),
        reply("unsupported"),
        "supported",
        '{"label": "supported"}',
        reply("supported", "x" * 301),
    ],
)
def test_bad_reply(bad_reply):
    """T-judge-25: a label of a different metric, a different case, an unknown
    label or a reply that breaks the reply form is a JudgeError."""
    complete = FakeComplete(bad_reply)
    with pytest.raises(JudgeError, match=r"^judge: citation: "):
        judge_citation(complete, TEST_PROMPT, claim=CLAIM, passage=PASSAGE)
    assert len(complete.calls) == 1


def test_prompt_with_other_fields():
    """T-judge-26: a prompt without the field passage, or with a field that the
    function does not give, is a JudgeError; no call."""
    for prompt in (
        "SYSTEM\n\nClaim: {claim}\n",
        "SYSTEM\n\nClaim: {claim}\nPassage: {passage}\nAnswer: {answer}\n",
    ):
        complete = FakeComplete(reply("supported"))
        with pytest.raises(JudgeError, match=r"^judge: citation: "):
            judge_citation(complete, prompt, claim=CLAIM, passage=PASSAGE)
        assert complete.calls == []


def test_prompt_file():
    """T-judge-27: judge_citation.txt has the prompt form, names each label, asks
    for the JSON reply with no code fence, and fills each input."""
    prompt = PROMPT_FILE.read_text(encoding="utf-8")
    system, _, template = prompt.partition("\n\n")
    for label in LABELS["citation"]:
        assert f"- {label}: " in system
    assert '{"label": ' in system
    assert "Do not use a code fence" in system
    complete = FakeComplete(reply("not_supported"))
    result = judge_citation(complete, prompt, claim=CLAIM, passage=PASSAGE)
    assert result.label == "not_supported"
    sent_system, user = complete.calls[0]
    assert sent_system == system
    assert CLAIM in user
    assert PASSAGE in user
    assert "{" not in template.replace("{claim}", "").replace("{passage}", "")
