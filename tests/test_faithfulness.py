"""Unit tests of faithfulness.py (card RAG 5.3, ARCHITECTURE.md §2.20 Part A).

No API call: a fake `create` gives fixed ChatCompletion objects and records each
request.
"""

import json
import os

import pytest
from openai.types.chat import ChatCompletion

from ragdemo.eval.faithfulness import Faithfulness, FaithfulnessError, faithfulness

MODEL = "gpt-6-luna"
EFFORT = "medium"
MAX_TOKENS = 4096
QUESTION = "What rest break am I entitled to during an 8-hour shift?"
ANSWER = "You get one 20-minute rest break. The break does not have to be paid."
CONTEXTS = [
    "Workers have the right to one uninterrupted 20 minute rest break.",
    "The break does not have to be paid.",
]


def completion(content: str, finish_reason: str = "stop") -> ChatCompletion:
    return ChatCompletion.model_validate(
        {
            "id": "fake",
            "object": "chat.completion",
            "created": 0,
            "model": MODEL,
            "choices": [
                {
                    "index": 0,
                    "finish_reason": finish_reason,
                    "message": {"role": "assistant", "content": content},
                }
            ],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }
    )


def statements_reply(*statements: str) -> ChatCompletion:
    return completion(json.dumps({"statements": list(statements)}))


def verdicts_reply(*verdicts: int) -> ChatCompletion:
    items = [
        {"statement": f"statement {i}", "reason": "fixed reason", "verdict": v}
        for i, v in enumerate(verdicts)
    ]
    return completion(json.dumps({"statements": items}))


class FakeCreate:
    def __init__(self, *replies: ChatCompletion | Exception) -> None:
        self.replies = list(replies)
        self.requests: list[dict] = []

    def __call__(self, **request):
        self.requests.append(request)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def run(create: FakeCreate, **changes) -> Faithfulness:
    arguments = {
        "model": MODEL,
        "effort": EFFORT,
        "max_tokens": MAX_TOKENS,
        "question": QUESTION,
        "answer": ANSWER,
        "contexts": CONTEXTS,
    }
    arguments.update(changes)
    return faithfulness(create, **arguments)


def message_text(request: dict) -> str:
    return "\n".join(str(m.get("content")) for m in request["messages"])


@pytest.mark.parametrize(
    ("verdicts", "expected"),
    [((1, 1), 1.0), ((1, 0), 0.5), ((0, 0), 0.0)],
)
def test_score_from_verdicts(verdicts, expected):
    """T-faith-01: score = supported statements / all statements (1, 0.5, 0)."""
    create = FakeCreate(statements_reply("a", "b"), verdicts_reply(*verdicts))
    assert run(create) == Faithfulness(expected)


def test_no_statement_gives_none():
    """T-faith-02: an answer with no statement (Ragas NaN) gives Faithfulness(None)."""
    create = FakeCreate(statements_reply())
    assert run(create) == Faithfulness(None)
    assert len(create.requests) == 1


def test_two_calls_in_order():
    """T-faith-03: exactly 2 calls for one answer: statements, then verdicts."""
    create = FakeCreate(statements_reply("a", "b"), verdicts_reply(1, 1))
    run(create)
    assert len(create.requests) == 2
    assert ANSWER in message_text(create.requests[0])
    second = message_text(create.requests[1])
    assert all(context in second for context in CONTEXTS)


def test_no_sampling_parameters():
    """T-faith-04: no request has temperature or top_p (rule 2), for a reasoning
    model name and for a model name that Ragas gives top_p to."""
    for model in (MODEL, "gpt-4o"):
        create = FakeCreate(statements_reply("a"), verdicts_reply(1))
        run(create, model=model)
        for request in create.requests:
            assert "temperature" not in request
            assert "top_p" not in request


def test_effort_and_token_limit():
    """T-faith-05: each request has reasoning_effort and the token limit (rule 3);
    the model name goes to each request."""
    create = FakeCreate(statements_reply("a"), verdicts_reply(1))
    run(create)
    for request in create.requests:
        assert request["model"] == MODEL
        assert request["reasoning_effort"] == EFFORT
        assert request["max_completion_tokens"] == MAX_TOKENS
        assert "max_tokens" not in request


def test_token_limit_other_model():
    """T-faith-06: for a model name that is not a reasoning model, Ragas sends the
    token limit as max_tokens."""
    create = FakeCreate(statements_reply("a"), verdicts_reply(1))
    run(create, model="gpt-4o")
    for request in create.requests:
        assert request["max_tokens"] == MAX_TOKENS
        assert request["reasoning_effort"] == EFFORT


def test_request_keys():
    """T-faith-07: the keys of one Ragas request (Part A fact): instructor JSON
    mode, and no key that the Chat Completions API does not know."""
    create = FakeCreate(statements_reply("a"), verdicts_reply(1))
    run(create)
    for request in create.requests:
        assert set(request) == {
            "model",
            "messages",
            "response_format",
            "max_completion_tokens",
            "reasoning_effort",
        }


def test_reply_that_does_not_parse():
    """T-faith-08: a reply that does not parse is an error after exactly one call
    (rule 1: no retry); the text keeps the cause."""
    create = FakeCreate(
        completion("this is not JSON"),
        statements_reply("a"),
        statements_reply("a"),
        statements_reply("a"),
    )
    with pytest.raises(FaithfulnessError, match=r"^faithfulness: Ragas cannot use"):
        run(create)
    assert len(create.requests) == 1


def test_verdict_reply_that_does_not_parse():
    """T-faith-09: a verdict reply that does not parse is an error; no third call."""
    create = FakeCreate(
        statements_reply("a"),
        completion('{"statements": [{"verdict": "maybe"}]}'),
        verdicts_reply(1),
    )
    with pytest.raises(FaithfulnessError, match=r"^faithfulness: "):
        run(create)
    assert len(create.requests) == 2


def test_finish_reason_length():
    """T-faith-10: a finish reason "length" is a FaithfulnessError (rule 6)."""
    create = FakeCreate(
        completion('{"statements": ["a"]}', finish_reason="length"),
        statements_reply("a"),
    )
    with pytest.raises(FaithfulnessError, match=r"^faithfulness: .*'length'"):
        run(create)
    assert len(create.requests) == 1


class ApiDown(Exception):
    pass


def test_create_error_not_caught():
    """T-faith-11: an error of create goes to the caller with no change."""
    error = ApiDown("connection reset")
    create = FakeCreate(error)
    with pytest.raises(ApiDown) as info:
        run(create)
    assert info.value is error
    assert len(create.requests) == 1


def test_create_error_in_second_call():
    """T-faith-12: an error of create in the verdict call is also not changed."""
    error = ApiDown("timeout")
    create = FakeCreate(statements_reply("a"), error)
    with pytest.raises(ApiDown) as info:
        run(create)
    assert info.value is error


def test_telemetry_off():
    """T-faith-13: RAGAS_DO_NOT_TRACK is "true" after the import (rule 4)."""
    assert os.environ["RAGAS_DO_NOT_TRACK"] == "true"


@pytest.mark.parametrize(
    "changes",
    [
        {"question": ""},
        {"question": "  \n"},
        {"answer": ""},
        {"answer": " "},
        {"contexts": []},
        {"contexts": ["a passage", ""]},
        {"contexts": ["a passage", "  "]},
        {"contexts": "a passage"},
        {"max_tokens": 0},
        {"max_tokens": -1},
        {"max_tokens": 1.5},
        {"max_tokens": True},
        {"max_tokens": "4096"},
    ],
)
def test_input_errors(changes):
    """T-faith-14: each input error is a FaithfulnessError, with no call."""
    create = FakeCreate()
    with pytest.raises(FaithfulnessError, match=r"^faithfulness: "):
        run(create, **changes)
    assert create.requests == []
