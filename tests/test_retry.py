import logging
from types import SimpleNamespace

import anthropic
import httpx2
import numpy as np
import openai
import pytest
from fake_clients import FakeAnthropic, FakeOpenAI, FakeStream, vector_of
from fake_pipeline import FakePipeline
from fastapi.testclient import TestClient
from test_pipeline import URLS, FakeBuild, chunks_of

from ragdemo import app, pipeline
from ragdemo.contract import check_result
from ragdemo.index.embed import VectorIndex
from ragdemo.retry import Retry, Retrying, retryable
from ragdemo.settings import SettingsError, load_config

REQUEST = httpx2.Request("POST", "https://api.example.invalid/v1")


def status_error(sdk, code):
    """An SDK error for the HTTP status `code`."""
    return sdk.APIStatusError(
        f"HTTP {code}", response=httpx2.Response(code, request=REQUEST), body=None
    )


def recording(waits):
    """A Retry of 2 retries, 1 s first wait, that records its waits."""
    return Retry(2, 1.0, sleep=waits.append)


def test_retryable_errors():
    """T-retry-01: RULES.md §7 (exception for the app, owner, 2026-12-06),
    ARCHITECTURE.md §2.37: a connection error, HTTP 429 and HTTP 5xx (500, 503,
    529) of both SDKs are retried; a timeout, HTTP 400, 401, 404 and an error that
    is not an SDK error are not."""
    for sdk in (anthropic, openai):
        assert retryable(sdk.APIConnectionError(request=REQUEST))
        for code in (429, 500, 503, 529):
            assert retryable(status_error(sdk, code)), (sdk.__name__, code)
        assert not retryable(sdk.APITimeoutError(request=REQUEST))
        for code in (400, 401, 404):
            assert not retryable(status_error(sdk, code)), (sdk.__name__, code)
    assert not retryable(ValueError("not an SDK error"))


def test_retry_waits_logs_and_returns(caplog):
    """T-retry-02: §2.37: after 2 retryable errors, the third try gives the
    result; the waits are 1 s and 2 s (the wait doubles); each retry writes one
    WARNING line with the module, the call, the error class and the wait."""
    waits = []
    errors = [
        status_error(anthropic, 529),
        anthropic.APIConnectionError(request=REQUEST),
    ]
    tries = []

    def request():
        tries.append(1)
        if errors:
            raise errors.pop(0)
        return "reply"

    with caplog.at_level(logging.WARNING, logger="ragdemo.retry"):
        assert recording(waits).call(request, "anthropic messages") == "reply"
    assert len(tries) == 3
    assert waits == [1.0, 2.0]
    lines = [record for record in caplog.records if record.name == "ragdemo.retry"]
    assert [record.levelno for record in lines] == [logging.WARNING] * 2
    assert (
        lines[0]
        .getMessage()
        .startswith("retry: anthropic messages: try 1 of 3 failed (APIStatusError: ")
    )
    assert lines[0].getMessage().endswith("next try in 1.0 s")
    assert "APIConnectionError" in lines[1].getMessage()


def test_retry_stops_after_the_last_try_and_on_other_errors():
    """T-retry-03: RULES.md §7 (fail loudly): after the last try (1 + 2 retries)
    the error of that try goes to the caller with no change; a timeout and an
    HTTP 400 go to the caller after one try, with no wait."""
    waits = []
    last = status_error(openai, 503)
    errors = [status_error(openai, 500), status_error(openai, 502), last]

    def failing():
        raise errors.pop(0)

    with pytest.raises(openai.APIStatusError) as raised:
        recording(waits).call(failing, "openai embeddings")
    assert raised.value is last and errors == [] and waits == [1.0, 2.0]

    for error in (
        anthropic.APITimeoutError(request=REQUEST),
        status_error(anthropic, 400),
    ):
        waits.clear()
        calls = []

        def once(error=error, calls=calls):
            calls.append(1)
            raise error

        with pytest.raises(type(error)):
            recording(waits).call(once, "anthropic messages")
        assert calls == [1] and waits == []


def test_app_config_is_loaded_and_logged(tmp_path, caplog):
    """T-retry-04: RULES.md §7 (parameters), ARCHITECTURE.md §5.6: Retry.load
    reads config/app.yaml (2 retries, 1.0 s) and logs each parameter; a missing,
    unknown or wrong value is a SettingsError that names the file and the key."""
    with caplog.at_level(logging.INFO, logger="ragdemo.retry"):
        loaded = Retry.load()
    assert (loaded.max_retries, loaded.wait_seconds) == (2, 1.0)
    logged = {record.getMessage() for record in caplog.records}
    assert {"retry: app_max_retries=2", "retry: app_retry_wait_seconds=1.0"} <= logged

    versions = "app_versions: [baseline, fixed]\n"
    cases = [
        ("app_retry_wait_seconds: 1.0\n" + versions, "app_max_retries"),
        (
            "app_max_retries: 2\napp_retry_wait_seconds: 1.0\nextra: 1\n" + versions,
            "extra",
        ),
        (
            "app_max_retries: -1\napp_retry_wait_seconds: 1.0\n" + versions,
            "app_max_retries",
        ),
        (
            "app_max_retries: 2\napp_retry_wait_seconds: 0\n" + versions,
            "app_retry_wait_seconds",
        ),
        ("app_max_retries: 2\napp_retry_wait_seconds: 1.0\n", "app_versions"),
        (
            "app_max_retries: 2\napp_retry_wait_seconds: 1.0\napp_versions: []\n",
            "app_versions",
        ),
    ]
    for text, key in cases:
        path = tmp_path / "app.yaml"
        path.write_text(text, encoding="utf-8")
        with pytest.raises(SettingsError, match=rf"settings: app\.yaml: .*{key}"):
            Retry.load(path)


def test_only_the_app_path_retries(tmp_path, monkeypatch):
    """T-retry-05: RULES.md §7, card RAG 9.5 ("the eval runs keep 0 retries"):
    with a Retry (the app: answer_stream), a failed embedding call and a failed
    answer call are retried and the result passes check_result; answer() (which
    the eval runner, the command line and POST /ask call) has no retry, so the
    first error goes to the caller after one call."""
    build = FakeBuild(tmp_path)
    build.embed_errors = [status_error(openai, 529)]
    build.answer_errors = [anthropic.APIConnectionError(request=REQUEST)]
    monkeypatch.setattr(pipeline, "build", build)
    waits = []

    # A new question each time, so that the embedding cache does not skip the
    # embedding call.
    events = list(
        pipeline.answer_stream("Is the break paid?", "GB", "fixed", recording(waits))
    )
    assert check_result(events[-1]["result"]).sources
    assert [client.calls for client in build.failing] == [2, 2]
    assert waits == [1.0, 1.0]

    with pytest.raises(openai.APIStatusError):
        pipeline.answer("Can I smoke on my break?", "GB", "fixed")
    assert [client.calls for client in build.failing] == [1, 0]


def test_retrying_client_keeps_the_request(tmp_path):
    """T-retry-06: §2.37: the wrapped client sends the same request to
    messages.create and embeddings.create (also stream=True), and gives the
    reply of the SDK client with no change; a connection error in the middle of
    a stream goes to the caller after one request (no retry in a stream)."""
    anthropic_client, openai_client = FakeAnthropic("Text."), FakeOpenAI()
    wrapped = Retry(2, 1.0, sleep=lambda wait: None)
    messages = wrapped.wrap(anthropic_client).messages
    reply = messages.create(model="m", max_tokens=10, messages=[])
    assert reply.content[-1].text == "Text."
    with messages.create(model="m", max_tokens=10, messages=[], stream=True) as events:
        assert next(iter(events)).type == "message_start"
    assert anthropic_client.requests == [
        {"model": "m", "max_tokens": 10, "messages": []},
        {"model": "m", "max_tokens": 10, "messages": [], "stream": True},
    ]
    embedded = wrapped.wrap(openai_client).embeddings.create(model="e", input=["a"])
    assert len(embedded.data) == 1 and openai_client.requests == [["a"]]

    # An error in the middle of a stream is not retried, also a connection error.
    broken = FakeStream(
        "A long answer.",
        fail_after=1,
        error=anthropic.APIConnectionError(request=REQUEST),
    )
    creates = []

    def create(**request):
        creates.append(request)
        return broken

    client = SimpleNamespace(messages=SimpleNamespace(create=create))
    stream = wrapped.wrap(client).messages.create(model="m", stream=True)
    with stream as events, pytest.raises(anthropic.APIConnectionError):
        list(events)
    assert len(creates) == 1


def test_build_wraps_the_clients_only_with_a_retry(monkeypatch):
    """T-retry-07: RULES.md §7, §2.37: the real pipeline.build(version, retry)
    wraps the OpenAI client of the embedder, the Anthropic client of the
    generator and the client of the reranker (fix3b); build(version) keeps the
    SDK clients with max_retries 0. Fake API keys and a fake index; no API call."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-anthropic-key")

    def index(folder, model, search=None):
        config = load_config(folder.name)
        chunks = chunks_of(URLS, config)
        vectors = np.array([vector_of(part.text) for part in chunks], dtype=np.float32)
        return VectorIndex(chunks, vectors)

    monkeypatch.setattr(pipeline.VectorIndex, "load", staticmethod(index))
    retry = Retry(2, 1.0)
    wrapped = pipeline.build("fix3b", retry)
    clients = [
        wrapped.retriever.vector.embedder.client,
        wrapped.generator.client,
        wrapped.reranker.client,
    ]
    assert all(isinstance(client, Retrying) for client in clients)
    plain = pipeline.build("fix3b")
    assert isinstance(plain.retriever.vector.embedder.client, openai.OpenAI)
    assert isinstance(plain.generator.client, anthropic.Anthropic)
    assert plain.generator.client.max_retries == 0
    assert plain.retriever.vector.embedder.client.max_retries == 0


def test_app_retries_only_the_stream(tmp_path, monkeypatch):
    """T-api-12: D-new-app-07, RULES.md §7, card RAG 12.3: app.create() with no
    function sends POST /ask to pipeline.answer() with no retry (as the eval), and
    builds the versions of app_versions (baseline, fixed, fixed-v2; card RAG
    12.10) one time, each with the Retry of config/app.yaml, for POST /ask/stream."""
    calls = []
    fake_build = FakeBuild(tmp_path)

    def answer(question, asker_region=None, version="fixed"):
        calls.append(("answer", question))
        return FakePipeline()(question, asker_region, version)

    def build(version, retry=None):
        calls.append(("build", version, retry.max_retries, retry.wait_seconds))
        return fake_build(version, retry)

    monkeypatch.setattr(pipeline, "answer", answer)
    monkeypatch.setattr(pipeline, "build", build)
    client = TestClient(app.create())
    assert client.post("/ask", json={"question": "Q?"}).status_code == 200
    assert client.post("/ask/stream", json={"question": "Q?"}).status_code == 200
    assert calls == [
        ("build", "baseline", 2, 1.0),
        ("build", "fixed", 2, 1.0),
        ("build", "fixed-v2", 2, 1.0),
        ("answer", "Q?"),
    ]
