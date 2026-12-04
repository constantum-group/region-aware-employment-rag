import json
from types import SimpleNamespace

import pytest
from openai.types.chat import ChatCompletion

from ragdemo.costs import CallLog, Prices
from ragdemo.eval.faithfulness import faithfulness
from ragdemo.eval.faithfulness_client import FaithfulnessClient, FaithfulnessClientError
from ragdemo.eval.score import load_eval_config
from ragdemo.files import REPO_ROOT
from ragdemo.settings import api_key

REQUEST = {
    "model": "gpt-6-luna",
    "messages": [{"role": "user", "content": "Split the answer into statements."}],
    "response_format": {"type": "json_object"},
    "max_completion_tokens": 4096,
    "reasoning_effort": "medium",
}


def completion(content='{"statements": ["a"]}', finish_reason="stop"):
    return ChatCompletion.model_validate(
        {
            "id": "fake",
            "object": "chat.completion",
            "created": 0,
            "model": "gpt-6-luna",
            "choices": [
                {
                    "index": 0,
                    "finish_reason": finish_reason,
                    "message": {"role": "assistant", "content": content},
                }
            ],
            "usage": {
                "prompt_tokens": 700,
                "completion_tokens": 30,
                "total_tokens": 730,
            },
        }
    )


class FakeOpenAIChat:
    """`client.chat.completions.create(**request)`. It replies with `reply` and
    records each request."""

    def __init__(self, reply=None):
        self.reply = reply or completion()
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **request):
        self.requests.append(request)
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


@pytest.fixture
def call_log(tmp_path):
    return CallLog(Prices.load(), tmp_path / "calls.jsonl")


def log_lines(call_log):
    if not call_log.path.is_file():
        return []
    return [json.loads(text) for text in call_log.path.read_text("utf-8").splitlines()]


def test_request_goes_to_the_api_unchanged(call_log):
    """T-faithclient-01: ARCHITECTURE.md §2.20: the Ragas request goes to the Chat
    Completions API with no change; one 'judge' call log line with the token counts
    of the reply; the result is the reply."""
    client = FakeOpenAIChat()
    reply = FaithfulnessClient(client, call_log).create(**REQUEST)
    assert client.requests == [REQUEST]
    assert reply.choices[0].message.content == '{"statements": ["a"]}'
    (line,) = log_lines(call_log)
    assert (line["purpose"], line["model"]) == ("judge", "gpt-6-luna")
    assert (line["input_tokens"], line["output_tokens"]) == (700, 30)


def test_connect_has_no_retry_and_the_timeout(call_log):
    """T-faithclient-02: RULES.md §7, D-new-libraries-06: the OpenAI client has
    max_retries 0 and the timeout judge_timeout_seconds."""
    config = load_eval_config(REPO_ROOT)
    client = FaithfulnessClient.connect(config, "sk-test-not-a-real-key", call_log)
    assert client.client.max_retries == 0
    assert client.client.timeout == config.judge_timeout_seconds == 120


def test_second_call_comes_from_the_cache(call_log):
    """T-faithclient-03: R-14, ARCHITECTURE.md §2.20: the same request a second time
    gives the same reply with no API call and no call log line."""
    first_client = FakeOpenAIChat()
    first = FaithfulnessClient(first_client, call_log).create(**REQUEST)
    other = FakeOpenAIChat(completion("other"))
    second = FaithfulnessClient(other, call_log).create(**REQUEST)
    assert second == first
    assert len(first_client.requests) == 1 and other.requests == []
    assert len(log_lines(call_log)) == 1


@pytest.mark.parametrize(
    ("change", "same"),
    [
        ({"max_completion_tokens": 8192}, True),
        ({"model": "gpt-6.1-terra"}, False),
        ({"reasoning_effort": "high"}, False),
        ({"messages": [{"role": "user", "content": "other"}]}, False),
        ({"response_format": {"type": "text"}}, False),
    ],
)
def test_cache_key_is_the_request_without_the_token_limit(call_log, change, same):
    """T-faithclient-04: ARCHITECTURE.md §2.20: the cache key is the request without
    the token limit: a change of the limit gives the same cache file, a change of
    each other key gives a different file."""
    client = FaithfulnessClient(None, call_log)
    changed = {**REQUEST, **change}
    assert (client.cache_path(changed) == client.cache_path(REQUEST)) is same


def test_incomplete_reply_is_logged_and_not_cached(call_log):
    """T-faithclient-05: RULES.md §7, ARCHITECTURE.md §2.20: a reply with the finish
    reason "length" is returned (faithfulness.py stops on it), the paid call is in
    the call log, and the reply is not cached."""
    client = FaithfulnessClient(
        FakeOpenAIChat(completion(finish_reason="length")), call_log
    )
    reply = client.create(**REQUEST)
    assert reply.choices[0].finish_reason == "length"
    assert len(log_lines(call_log)) == 1
    assert not client.cache_path(REQUEST).exists()


def test_api_error_is_not_caught(call_log):
    """T-faithclient-06: RULES.md §7: an error of the API call goes to the caller
    unchanged; no call log line, no cache file."""
    error = ConnectionError("API down")
    client = FaithfulnessClient(FakeOpenAIChat(error), call_log)
    with pytest.raises(ConnectionError) as raised:
        client.create(**REQUEST)
    assert raised.value is error
    assert log_lines(call_log) == []
    assert not client.cache_path(REQUEST).exists()


def test_cache_file_that_is_not_a_reply_fails(call_log):
    """T-faithclient-08: RULES.md §7, ARCHITECTURE.md §2.20: a cache file that is
    not a reply raises FaithfulnessClientError with the file name; no API call."""
    client = FakeOpenAIChat()
    faithful = FaithfulnessClient(client, call_log)
    path = faithful.cache_path(REQUEST)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{}", encoding="utf-8")
    with pytest.raises(FaithfulnessClientError, match=f"{path.name} is not a reply"):
        faithful.create(**REQUEST)
    assert client.requests == []


def test_reply_without_usage_fails(call_log):
    """T-faithclient-09: RULES.md §7, ARCHITECTURE.md §2.20: a reply with no token
    usage raises FaithfulnessClientError and is not cached."""
    reply = completion()
    reply.usage = None
    faithful = FaithfulnessClient(FakeOpenAIChat(reply), call_log)
    with pytest.raises(FaithfulnessClientError, match="no token usage"):
        faithful.create(**REQUEST)
    assert not faithful.cache_path(REQUEST).exists()


@pytest.mark.model
def test_real_faithfulness_call_pair():
    """T-faithclient-07 (model): card RAG 5.3, ARCHITECTURE.md §2.20: one real
    faithfulness score of one answer with the judge model on Chat Completions: the
    API accepts the Ragas request (response_format with reasoning_effort), the
    answer gives a statement, the value is in [0, 1], and the score costs 2 calls
    (or cache hits, which cost nothing). The test does not ask for a high value:
    the verdict step is literal (§2.20, Limits; this answer got 0 on 2026-12-03,
    because "you get a break" is not the same as "the right to a break")."""
    config = load_eval_config(REPO_ROOT)
    client = FaithfulnessClient.connect(
        config, api_key("OPENAI_API_KEY"), CallLog(Prices.load())
    )
    passage = (
        "Workers have the right to one uninterrupted 20 minute rest break during "
        "their working day, if they work more than 6 hours a day."
    )
    result = faithfulness(
        client.create,
        model=config.faithfulness_model,
        effort=config.judge_effort,
        max_tokens=config.faithfulness_max_tokens,
        question="Do I get a rest break if I work 8 hours a day?",
        answer="Yes. If you work more than 6 hours a day, you get one "
        "uninterrupted 20 minute rest break.",
        contexts=[passage],
    )
    assert result.value is not None and 0 <= result.value <= 1
    assert client.calls + client.hits == 2
