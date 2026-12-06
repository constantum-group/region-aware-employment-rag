import json
import time
from types import SimpleNamespace

import anthropic
import httpx2
import pytest
from fake_clients import FakeAnthropic, FakeStream
from fake_pipeline import REFUSE_MARKER, FakePipeline
from fastapi.testclient import TestClient
from test_pipeline import FakeBuild

from ragdemo import app, pipeline
from ragdemo.contract import REFUSAL_TEXT, RESULT_KEYS, AnswerInputError, check_result
from ragdemo.costs import CallLog, Prices
from ragdemo.files import REPO_ROOT
from ragdemo.generate.baseline import BaselineGenerator, Generated, GenerateError
from ragdemo.generate.grounded import AnswerText, GroundedV3Generator
from ragdemo.settings import load_config

CHUNKS = ["[GB] Rest breaks\n\nA 20-minute break.", "[NI] Rest breaks\n\nThe same."]
QUESTION = "How long is my break?"


@pytest.fixture
def call_log(tmp_path):
    return CallLog(Prices.load(), tmp_path / "calls.jsonl")


def reply(answer, refused=False):
    return json.dumps({"answer": answer, "refused": refused})


def fed(text, size):
    """The pieces of AnswerText for `text` sent in pieces of `size` characters."""
    decoder = AnswerText()
    return [
        decoder.feed(text[start : start + size]) for start in range(0, len(text), size)
    ]


def test_answer_text_of_a_reply_in_pieces():
    """T-stream-01: ARCHITECTURE.md §2.37: AnswerText gives the text of the JSON
    key `answer` as it comes; with each piece size (1 to 9 characters) the pieces
    join to the value of json.loads, also with escapes (a new line, a quote, a
    backslash, \\u00e9 and a surrogate pair) that are cut between two pieces, and
    with `refused` before `answer`. Nothing comes before the key. A wrong escape
    raises GenerateError with the module name."""
    answer = 'Line 1 [1].\nHe said "yes" \\ café 😀 [2]'
    for text in (reply(answer), json.dumps({"refused": False, "answer": answer})):
        for size in range(1, 10):
            pieces = fed(text, size)
            assert "".join(pieces) == json.loads(text)["answer"], (text, size)
    raw = '{"answer": "caf\\u00e9 \\ud83d\\ude00", "refused": false}'
    assert "".join(fed(raw, 3)) == "café 😀"
    assert AnswerText().feed('{"refused": false, "ans') == ""
    with pytest.raises(
        GenerateError, match="generate: the streamed reply has a wrong escape"
    ):
        AnswerText().feed('{"answer": "a\\x')


def stream_items(generator):
    items = list(generator.stream(QUESTION, CHUNKS))
    return [item for item in items if isinstance(item, str)], items[-1]


def test_grounded_stream_is_the_answer_of_generate(call_log):
    """T-stream-02: card RAG 9.5, PLAN.md R-17, ARCHITECTURE.md §2.37: the
    streamed grounded answer sends the request of generate() plus stream=True;
    its text pieces join to the answer; the last item is the Generated of
    generate() (text, markers) with one call log line of the same tokens."""
    text = reply("In GB you get 20 minutes [1]. NI is the same [2].")
    client = FakeAnthropic(structured=lambda request: text)
    generator = GroundedV3Generator(client, load_config("fixed"), call_log)
    expected = generator.generate(QUESTION, CHUNKS)
    pieces, last = stream_items(generator)
    assert isinstance(last, Generated)
    assert last.text == expected.text and last.markers == expected.markers == (1, 2)
    assert "".join(pieces) == expected.text and len(pieces) > 1
    created, streamed = client.requests
    assert streamed == {**created, "stream": True}
    assert [(call.input_tokens, call.output_tokens) for call in last.calls] == [
        (1000, 50)
    ]
    assert len(call_log.path.read_text(encoding="utf-8").splitlines()) == 2


def test_baseline_stream_skips_the_thinking(call_log):
    """T-stream-03: §2.37: the streamed baseline answer gives the text pieces of
    the reply (not the thinking piece) and then the Generated of the full text,
    as generate()."""
    client = FakeAnthropic("  You get a 20-minute break.\n")
    generator = BaselineGenerator(client, load_config("baseline"), call_log)
    pieces, last = stream_items(generator)
    assert "".join(pieces) == "  You get a 20-minute break.\n"
    assert last.text == generator.generate(QUESTION, CHUNKS).text
    assert "Thinking." not in "".join(pieces)


def test_stream_errors_are_those_of_generate(call_log):
    """T-stream-04: §2.34 and §2.37 (no fallback, RULES.md §7): a streamed reply
    that stops at max_tokens, or whose `refused` does not agree with the text,
    raises the GenerateError of generate() after its call log line; an error in
    the middle of the stream goes to the caller with no log line, and the stream
    is closed."""
    config = load_config("fixed")
    cases = [
        (
            FakeAnthropic(
                stop_reason="max_tokens", structured=lambda r: reply("A [1].")
            ),
            "the answer stopped with 'max_tokens'",
        ),
        (
            FakeAnthropic(structured=lambda r: reply("A [1].", refused=True)),
            "'refused' is True, but the answer is not the refusal text",
        ),
    ]
    for client, message in cases:
        with pytest.raises(GenerateError, match=message):
            list(GroundedV3Generator(client, config, call_log).stream(QUESTION, CHUNKS))
    lines = call_log.path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2

    broken = FakeStream(
        reply("A long answer [1]."),
        fail_after=2,
        error=anthropic.APIConnectionError(
            request=httpx2.Request("POST", "https://x.invalid")
        ),
    )
    client = SimpleNamespace(messages=SimpleNamespace(create=lambda **request: broken))
    with pytest.raises(anthropic.APIConnectionError):
        list(GroundedV3Generator(client, config, call_log).stream(QUESTION, CHUNKS))
    assert broken.closed
    assert len(call_log.path.read_text(encoding="utf-8").splitlines()) == 2


def test_answer_stream_events_and_result(tmp_path, monkeypatch):
    """T-stream-05: card RAG 9.5, PLAN.md R-17, §2.37: answer_stream() gives the
    sources first, then text pieces that join to the answer, then one result
    that passes check_result and equals the answer() result of the same question
    (except latency_ms), for baseline and fixed; an exact refusal has refused
    true. A wrong input raises AnswerInputError before any build."""
    build = FakeBuild(tmp_path)
    monkeypatch.setattr(pipeline, "build", build)
    for version in ("baseline", "fixed"):
        events = list(pipeline.answer_stream(QUESTION, "GB", version))
        kinds = [event["type"] for event in events]
        assert kinds[0] == "sources" and kinds[-1] == "result"
        assert set(kinds[1:-1]) == {"text"}
        result = check_result(events[-1]["result"]).model_dump()
        expected = check_result(pipeline.answer(QUESTION, "GB", version)).model_dump()
        # The embedding of the question is in the cache after the first call, so
        # only `tokens`, `cost_usd` and `latency_ms` can differ.
        varying = {"tokens": 0, "cost_usd": 0, "latency_ms": 0}
        assert {**result, **varying} == {**expected, **varying}
        assert result["tokens"] >= 1000 + 50
        assert events[0]["sources"] == expected["sources"]
        pieces = "".join(event["text"] for event in events[1:-1])
        assert pieces.strip() == result["answer"]

    build.text = REFUSAL_TEXT
    events = list(pipeline.answer_stream("Minimum wage in France?", None, "fixed"))
    assert events[-1]["result"]["refused"] is True
    built = len(build.versions)
    for wrong in ({"question": " "}, {"version": "fix9"}, {"asker_region": "UK"}):
        arguments = {
            "question": QUESTION,
            "asker_region": None,
            "version": "fixed",
            **wrong,
        }
        with pytest.raises(AnswerInputError):
            pipeline.answer_stream(**arguments)
    assert len(build.versions) == built


class FakeStreamPipeline(FakePipeline):
    """The fake answer_stream(): the events of the fake answer() result. `fail`
    raises after the sources (an error in the middle of the stream)."""

    def __init__(self, fail=None):
        super().__init__()
        self.fail = fail

    def stream(self, question, asker_region=None, version="fixed"):
        result = self(question, asker_region, version)
        return self._events(result)

    def _events(self, result):
        yield {"type": "sources", "sources": result["sources"]}
        if self.fail is not None:
            raise self.fail
        middle = len(result["answer"]) // 2
        for piece in (result["answer"][:middle], result["answer"][middle:]):
            yield {"type": "text", "text": piece}
        yield {"type": "result", "result": result}


def stream_client(fake):
    return TestClient(app.create(fake, fake.stream))


def lines(response):
    return [json.loads(line) for line in response.text.splitlines()]


def test_ask_stream_sends_json_lines():
    """T-api-10: card RAG 9.5, ARCHITECTURE.md §2.37: POST /ask/stream gives
    HTTP 200, media type application/x-ndjson, one JSON event on each line:
    sources, text pieces, and the checked result with exactly the 7 keys of §2.2;
    a refusal comes back with refused true and the exact text."""
    fake = FakeStreamPipeline()
    response = stream_client(fake).post(
        "/ask/stream", json={"question": "Q?", "region": "NI", "version": "baseline"}
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/x-ndjson")
    events = lines(response)
    assert [event["type"] for event in events] == ["sources", "text", "text", "result"]
    assert tuple(events[-1]["result"]) == RESULT_KEYS
    assert events[1]["text"] + events[2]["text"] == events[-1]["result"]["answer"]
    assert fake.calls == [("Q?", "NI", "baseline")]

    refused = lines(
        stream_client(fake).post("/ask/stream", json={"question": f"Q {REFUSE_MARKER}"})
    )
    assert refused[-1]["result"]["refused"] is True
    assert refused[-1]["result"]["answer"] == REFUSAL_TEXT


def test_ask_stream_errors():
    """T-api-11: §2.37, RULES.md §7: before the first event, a wrong input gives
    HTTP 422 and a pipeline or SDK error HTTP 502, as /ask; after the first event,
    an error is the last line {"type": "error", "detail": <module and cause>};
    a result that breaks the contract is an error line with `contract: `; a
    stream with no event gives HTTP 502 `app: the answer stream gave no event`."""
    fake = FakeStreamPipeline()
    client = stream_client(fake)
    response = client.post("/ask/stream", json={"question": "  "})
    assert response.status_code == 422
    assert response.json()["detail"].startswith("pipeline: question must be a text")

    def failing(question, asker_region=None, version="fixed"):
        raise anthropic.APIConnectionError(
            request=httpx2.Request("POST", "https://x.invalid")
        )

    response = TestClient(app.create(fake, failing)).post(
        "/ask/stream", json={"question": "Q"}
    )
    assert response.status_code == 502
    assert response.json() == {
        "detail": "anthropic: APIConnectionError: Connection error."
    }

    broken = FakeStreamPipeline(fail=GenerateError("generate: the answer has no text"))
    events = lines(stream_client(broken).post("/ask/stream", json={"question": "Q"}))
    assert [event["type"] for event in events] == ["sources", "error"]
    assert events[-1]["detail"] == "generate: the answer has no text"

    def no_keys(question, asker_region=None, version="fixed"):
        yield {"type": "sources", "sources": []}
        yield {"type": "result", "result": {"answer": "A"}}

    events = lines(
        TestClient(app.create(fake, no_keys)).post(
            "/ask/stream", json={"question": "Q"}
        )
    )
    assert events[-1]["type"] == "error"
    assert events[-1]["detail"].startswith("contract: the result keys are wrong")

    def empty(question, asker_region=None, version="fixed"):
        return iter([])

    response = TestClient(app.create(fake, empty)).post(
        "/ask/stream", json={"question": "Q"}
    )
    assert response.status_code == 502
    assert response.json() == {"detail": "app: the answer stream gave no event"}


def test_page_streams_the_answer():
    """T-app-02: card RAG 9.5, ARCHITECTURE.md §2.26 and §2.37: the ask page asks
    POST /ask/stream (not /ask), reads the reply in lines, shows the sources
    first and the state "Thinking…" until the first text piece, and shows the
    error line of the stream as the error state."""
    page = (REPO_ROOT / "app" / "index.html").read_text(encoding="utf-8")
    assert 'fetch("/ask/stream"' in page and 'fetch("/ask",' not in page
    assert "getReader()" in page and "TextDecoder" in page
    assert "Thinking…" in page
    for kind in ('"sources"', '"text"', '"result"', '"error"'):
        assert kind in page


@pytest.mark.model
def test_real_stream_of_fixed(capsys):
    """T-stream-06: card RAG 9.5 "the app streams": POST /ask/stream on the real
    pipeline (version fixed, with the retry of config/app.yaml) gives the sources,
    text pieces and a checked result whose answer is the joined pieces; the time
    to the sources and to the first text piece is printed for
    docs/production.md. Real API calls (1 answer, about USD 0.001)."""
    client = TestClient(app.create())
    start = time.perf_counter()
    times = {}
    events = []
    with client.stream(
        "POST",
        "/ask/stream",
        json={
            "question": "How long is the rest break for a 7-hour day?",
            "region": "GB",
        },
    ) as response:
        assert response.status_code == 200
        for line in response.iter_lines():
            event = json.loads(line)
            times.setdefault(event["type"], round((time.perf_counter() - start) * 1000))
            events.append(event)
    assert events[0]["type"] == "sources" and events[-1]["type"] == "result"
    result = check_result(events[-1]["result"])
    pieces = "".join(event["text"] for event in events if event["type"] == "text")
    assert pieces.strip() == result.answer
    with capsys.disabled():
        print(
            f"\nT-stream-06: sources {times['sources']} ms, first text "
            f"{times.get('text')} ms, result {times['result']} ms, "
            f"{sum(event['type'] == 'text' for event in events)} text pieces"
        )
