import json

import pytest
from fake_clients import FakeOpenAIJudge

from ragdemo.costs import CallLog, Prices
from ragdemo.eval.judge import Judgement, judge_refusal
from ragdemo.eval.judge_client import JudgeClient, JudgeClientError
from ragdemo.eval.score import load_eval_config, load_judge_prompts
from ragdemo.files import REPO_ROOT
from ragdemo.settings import api_key

REPLY = '{"label": "answered", "reason": "It answers."}'


@pytest.fixture
def call_log(tmp_path):
    return CallLog(Prices.load(), tmp_path / "calls.jsonl")


@pytest.fixture
def config():
    return load_eval_config(REPO_ROOT)


def log_lines(call_log):
    if not call_log.path.is_file():
        return []
    return [json.loads(text) for text in call_log.path.read_text("utf-8").splitlines()]


def test_request_has_the_judge_settings(call_log, config):
    """T-judgeclient-01: ARCHITECTURE.md §2.19, D-new-setup-10: one Responses API
    request with judge_model, judge_effort and judge_max_tokens of config/eval.yaml,
    the system text as instructions, the user text as input, and no temperature;
    one 'judge' call log line; the result is the reply text."""
    client = FakeOpenAIJudge(REPLY)
    text = JudgeClient(client, config, call_log).complete("SYSTEM", "USER")
    assert text == REPLY
    (request,) = client.requests
    assert request == {
        "model": "gpt-6-luna",
        "instructions": "SYSTEM",
        "input": "USER",
        "reasoning": {"effort": "medium"},
        "max_output_tokens": 2048,
    }
    (line,) = log_lines(call_log)
    assert (line["purpose"], line["model"], line["input_tokens"]) == (
        "judge",
        "gpt-6-luna",
        800,
    )
    assert line["output_tokens"] == 40


def test_connect_has_no_retry_and_the_timeout(call_log, config):
    """T-judgeclient-02: RULES.md §7, D-new-libraries-06: the OpenAI client has
    max_retries 0 and the timeout judge_timeout_seconds."""
    judge = JudgeClient.connect(config, "sk-test-not-a-real-key", call_log)
    assert judge.client.max_retries == 0
    assert judge.client.timeout == config.judge_timeout_seconds == 120


def test_second_call_comes_from_the_cache(call_log, config):
    """T-judgeclient-03: R-14, ARCHITECTURE.md §2.19: the same model, effort, system
    and user text a second time gives the same reply with no API call and no call
    log line."""
    client = FakeOpenAIJudge(REPLY)
    judge = JudgeClient(client, config, call_log)
    first = judge.complete("SYSTEM", "USER")
    other = FakeOpenAIJudge("other")
    second = JudgeClient(other, config, call_log).complete("SYSTEM", "USER")
    assert first == second == REPLY
    assert len(client.requests) == 1 and other.requests == []
    assert len(log_lines(call_log)) == 1


@pytest.mark.parametrize(
    "change",
    [
        {"judge_model": "gpt-6.1-terra"},
        {"judge_effort": "high"},
        {"system": "SYSTEM 2"},
        {"user": "USER 2"},
    ],
)
def test_cache_key_has_model_effort_system_user(call_log, config, change):
    """T-judgeclient-04: ARCHITECTURE.md §2.19: the cache key is the model, the
    effort, the system text and the user text; a change of one of them gives a
    different cache file."""
    texts = {"system": "SYSTEM", "user": "USER"}
    first = JudgeClient(None, config, call_log).cache_path(**texts)
    settings = {name: value for name, value in change.items() if name not in texts}
    texts.update({name: value for name, value in change.items() if name in texts})
    changed = config.model_copy(update=settings)
    assert JudgeClient(None, changed, call_log).cache_path(**texts) != first


def test_incomplete_reply_fails_after_it_is_logged(call_log, config):
    """T-judgeclient-05: D-new-setup-10, RULES.md §7: a reply that stops at the
    token limit raises JudgeClientError with the status; the paid call is in the
    call log; the reply is not cached, so a new score asks again."""
    client = FakeOpenAIJudge(REPLY, status="incomplete")
    judge = JudgeClient(client, config, call_log)
    with pytest.raises(JudgeClientError, match="judge_client: .*'incomplete'"):
        judge.complete("SYSTEM", "USER")
    assert len(log_lines(call_log)) == 1
    assert not judge.cache_path("SYSTEM", "USER").exists()


def test_empty_reply_fails(call_log, config):
    """T-judgeclient-06: RULES.md §7: a complete reply with no text raises
    JudgeClientError and is not cached."""
    judge = JudgeClient(FakeOpenAIJudge("  \n"), config, call_log)
    with pytest.raises(JudgeClientError, match="judge_client: the reply has no text"):
        judge.complete("SYSTEM", "USER")
    assert not judge.cache_path("SYSTEM", "USER").exists()


def test_api_error_is_not_caught(call_log, config):
    """T-judgeclient-07: RULES.md §7: an error of the API call goes to the caller
    unchanged; no call log line, no cache file."""
    error = ConnectionError("API down")

    def failing(**request):
        raise error

    client = FakeOpenAIJudge(REPLY)
    client.responses.create = failing
    judge = JudgeClient(client, config, call_log)
    with pytest.raises(ConnectionError) as raised:
        judge.complete("SYSTEM", "USER")
    assert raised.value is error
    assert log_lines(call_log) == []
    assert not judge.cache_path("SYSTEM", "USER").exists()


@pytest.mark.model
def test_real_judge_call_gives_a_label(config):
    """T-judgeclient-08 (model): card RAG 5.6, ARCHITECTURE.md §2.19: one real call
    of the judge model with prompts/judge_refusal.txt gives a refusal label that the
    judge core accepts, and one 'judge' call log line (or a cache hit, which costs
    nothing). The answer is the exact refusal text, so the label is 'refused'."""
    call_log = CallLog(Prices.load())
    judge = JudgeClient.connect(config, api_key("OPENAI_API_KEY"), call_log)
    judgement = judge_refusal(
        judge.complete,
        load_judge_prompts().refusal,
        question="Can my employer read my private messages on a work laptop?",
        answer="This isn't covered by these documents.",
        judge_reason_max_chars=config.judge_reason_max_chars,
    )
    assert isinstance(judgement, Judgement)
    assert judgement.label == "refused"
    assert judge.calls + judge.hits == 1
