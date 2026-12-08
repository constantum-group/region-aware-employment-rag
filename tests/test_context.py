import hashlib
import json

import pytest
from fake_clients import FakeAnthropic

from ragdemo.costs import CallLog, Prices
from ragdemo.index.chunk import Chunk
from ragdemo.index.context import (
    ContextError,
    ContextLines,
    ContextPrompt,
    ContextWriter,
    SearchLines,
    main,
    page_of,
    page_texts,
    run,
)
from ragdemo.settings import load, load_config

PAGE_A = "https://www.gov.uk/rest-breaks-work"
PAGE_B = "https://www.nidirect.gov.uk/articles/rest-breaks"
CHUNKS = [
    Chunk(
        f"{PAGE_A}#chunk-000", PAGE_A, "[GB] Rest breaks › Breaks\n\nA 20-minute break."
    ),
    Chunk(
        f"{PAGE_A}#chunk-001", PAGE_A, "[GB] Rest breaks › Daily rest\n\n11 hours rest."
    ),
    Chunk(
        f"{PAGE_B}#chunk-000", PAGE_B, "[NI] Rest breaks › Breaks\n\nThe same {break}."
    ),
]


@pytest.fixture
def call_log(tmp_path):
    return CallLog(Prices.load(), tmp_path / "calls.jsonl")


def logged(call_log):
    return [json.loads(line) for line in call_log.path.read_text("utf-8").splitlines()]


def writer_with(client, call_log, prompt=None):
    return ContextWriter(
        client, load_config("fix10"), call_log, prompt or ContextPrompt.read()
    )


def test_prompt_file():
    """T-fix10-03: ARCHITECTURE.md §2.40: prompts/context.txt has a system paragraph and a template with {page} and {chunk}; the message fills both in one pass, so braces or the word {chunk} in the page text do not change it; the sha256 is that of the file bytes; a prompt file with no {chunk} stops with ContextError."""
    prompt = ContextPrompt.read()
    assert (
        prompt.system and "{page}" in prompt.template and "{chunk}" in prompt.template
    )
    message = prompt.message("Page with {chunk} and {x}.", "The part.")
    assert "Page with {chunk} and {x}." in message and "The part." in message
    assert "{page}" not in message
    assert prompt.sha256 == hashlib.sha256(ContextPrompt.PATH.read_bytes()).hexdigest()


def test_wrong_prompt_file(tmp_path):
    """T-fix10-03 (error): a prompt file with no template, with no {chunk}, or with no system paragraph stops with ContextError."""
    for text in (
        "Only a system paragraph.",
        "System.\n\nThe page: {page}",
        "\n\nThe page: {page} {chunk}",
    ):
        path = tmp_path / "context.txt"
        path.write_text(text, encoding="utf-8")
        with pytest.raises(ContextError, match="context: context.txt"):
            ContextPrompt.read(path)


def test_writer_request_and_line(call_log):
    """T-fix10-04: §2.40, D-new-fixedv2-10: one request with context_model, context_max_tokens, the system paragraph, the page and the chunk in the message and thinking disabled (no output_config, no retry); one call log line with the purpose "context"; each run of white space in the reply becomes one space."""
    client = FakeAnthropic(text="  How long is my break?\nDo I get paid for it?  ")
    line, call = writer_with(client, call_log).write("The page.", "The part.")
    assert line == "How long is my break? Do I get paid for it?"
    (request,) = client.requests
    assert request["model"] == "claude-haiku-5-5" and request["max_tokens"] == 300
    assert request["thinking"] == {"type": "disabled"}
    assert "output_config" not in request
    content = request["messages"][0]["content"]
    assert "The page." in content and "The part." in content
    assert request["system"] == ContextPrompt.read().system
    assert [(x["purpose"], x["model"]) for x in logged(call_log)] == [
        ("context", "claude-haiku-5-5")
    ]
    assert call.input_tokens == 1000 and call.output_tokens == 50


@pytest.mark.parametrize(
    ("client", "message"),
    [
        (FakeAnthropic(stop_reason="max_tokens"), "stopped with 'max_tokens'"),
        (FakeAnthropic(text=" \n "), "the reply has no text"),
    ],
)
def test_writer_errors(call_log, client, message):
    """T-fix10-04 (errors): RULES.md §7: a stop that is not end_turn or a reply with no text stops with ContextError after the call log line (no cut line, no empty line)."""
    with pytest.raises(ContextError, match=message):
        writer_with(client, call_log).write("The page.", "The part.")
    assert len(logged(call_log)) == 1


def test_writer_needs_context_model(call_log):
    """T-fix10-04 (config): a config with no context_model cannot make a writer."""
    with pytest.raises(ContextError, match="no context_model"):
        ContextWriter(
            FakeAnthropic(), load_config("fix9b"), call_log, ContextPrompt.read()
        )


def test_pages():
    """T-fix10-07: §2.40: the page of a chunk is its id without #chunk-NNN; the page text is the texts of its chunks in order with an empty line between; an id that is not <page>#chunk-NNN stops with ContextError."""
    assert page_of(CHUNKS[1]) == PAGE_A
    assert page_texts(CHUNKS) == {
        PAGE_A: CHUNKS[0].text + "\n\n" + CHUNKS[1].text,
        PAGE_B: CHUNKS[2].text,
    }
    with pytest.raises(ContextError, match="not a chunk id"):
        page_of(Chunk("https://x/a", "https://x/a", "Text."))


def write_chunks(folder, chunks):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / Chunk.FILE).write_text(
        "".join(json.dumps(part.to_json()) + "\n" for part in chunks), encoding="utf-8"
    )


@pytest.fixture
def fake_keys(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-anthropic-key")


def test_run_writes_each_missing_line(tmp_path, call_log, fake_keys):
    """T-fix10-05: card RAG 12.8, §2.40: make context writes one line for each chunk of the version, with the text of its own page in the request, to data/context/<context_model>.jsonl; a second run makes no call; a chunk with a changed text gets a new line, and the old lines stay in the file."""
    index_dir, lines_dir = tmp_path / "index", tmp_path / "context"
    write_chunks(index_dir / "fix10", CHUNKS)
    client = FakeAnthropic(text="What is my break?")
    path = run(
        "fix10",
        index_dir=index_dir,
        lines_dir=lines_dir,
        writer=writer_with(client, call_log),
    )
    assert path == lines_dir / "claude-haiku-5-5.jsonl"
    assert len(client.requests) == 3
    first = client.requests[0]["messages"][0]["content"]
    assert CHUNKS[1].text in first and CHUNKS[2].text not in first
    records = [json.loads(line) for line in path.read_text("utf-8").splitlines()]
    assert [r["line"] for r in records] == ["What is my break?"] * 3
    assert set(records[0]) == {"chunk_sha256", "prompt_sha256", "line"}

    again = FakeAnthropic()
    run(
        "fix10",
        index_dir=index_dir,
        lines_dir=lines_dir,
        writer=writer_with(again, call_log),
    )
    assert again.requests == []

    changed = [CHUNKS[0], CHUNKS[1], Chunk(CHUNKS[2].chunk_id, PAGE_B, "New text.")]
    write_chunks(index_dir / "fix10", changed)
    third = FakeAnthropic()
    run(
        "fix10",
        index_dir=index_dir,
        lines_dir=lines_dir,
        writer=writer_with(third, call_log),
    )
    assert len(third.requests) == 1
    assert len(path.read_text("utf-8").splitlines()) == 4


def test_run_errors(tmp_path, call_log, fake_keys):
    """T-fix10-05 (errors): a version with no context_model, or with no chunks file, stops with ContextError before any call; the command gives exit code 2 for a wrong argument count and 1 for an error."""
    client = FakeAnthropic()
    with pytest.raises(ContextError, match="has no context_model"):
        run(
            "fix9b",
            index_dir=tmp_path,
            lines_dir=tmp_path,
            writer=writer_with(client, call_log),
        )
    with pytest.raises(ContextError, match="run make chunk VERSION=fix10"):
        run(
            "fix10",
            index_dir=tmp_path,
            lines_dir=tmp_path,
            writer=writer_with(client, call_log),
        )
    assert client.requests == []
    assert main([]) == 2 and main(["fix10", "dev"]) == 2
    assert (
        main(
            ["fix9b"],
            index_dir=tmp_path,
            lines_dir=tmp_path,
            writer=writer_with(client, call_log),
        )
        == 1
    )


def test_lines_and_search_texts(tmp_path):
    """T-fix10-06: §2.40: a line is found by the sha256 of the chunk text and of the prompt; a missing line stops with ContextError that names the chunk; the search text is the chunk text, an empty line and the line, only for the targets of context_use; a file line that is not a record stops with its line number."""
    lines = ContextLines.load("claude-haiku-5-5", "a" * 64, tmp_path)
    lines.add(CHUNKS[0], "Line zero.")
    lines.add(CHUNKS[1], "Line one.")
    lines.save()
    loaded = ContextLines.load("claude-haiku-5-5", "a" * 64, tmp_path)
    assert loaded.line_of(CHUNKS[1]) == "Line one."
    other_prompt = ContextLines.load("claude-haiku-5-5", "b" * 64, tmp_path)
    with pytest.raises(ContextError, match=f"no search line for {CHUNKS[0].chunk_id}"):
        other_prompt.line_of(CHUNKS[0])

    two = CHUNKS[:2]
    vector = SearchLines(loaded, "vector")
    assert vector.texts(two, "vector") == [
        CHUNKS[0].text + "\n\nLine zero.",
        CHUNKS[1].text + "\n\nLine one.",
    ]
    assert vector.texts(two, "keyword") is None
    assert SearchLines(loaded, "keyword").texts(two, "vector") is None
    both = SearchLines(loaded, "both")
    assert both.texts(two, "keyword") == both.texts(two, "vector")

    (tmp_path / "claude-haiku-5-5.jsonl").write_text(
        '{"line": "x"}\n', encoding="utf-8"
    )
    with pytest.raises(ContextError, match="claude-haiku-5-5.jsonl line 1"):
        ContextLines.load("claude-haiku-5-5", "a" * 64, tmp_path)


def test_search_lines_of_config(tmp_path):
    """T-fix10-06 (config): SearchLines.of gives None for a config with no context_model (fix9b, fixed) and the lines of context_model with the context_use of the config (fix10)."""
    assert SearchLines.of(load_config("fix9b"), tmp_path) is None
    assert SearchLines.of(load_config("fixed"), tmp_path) is None
    search = SearchLines.of(load_config("fix10"), tmp_path)
    assert search.use == load_config("fix10").context_use
    assert search.lines.path == tmp_path / "claude-haiku-5-5.jsonl"
    assert search.lines.prompt_sha256 == ContextPrompt.read().sha256


@pytest.mark.model
def test_real_line_request():
    """T-fix10-11 (model): D-new-fixedv2-10, ARCHITECTURE.md §2.40: Claude Haiku 5.5 accepts the request of the writer (thinking disabled, no effort field) and gives one line of questions within context_max_tokens; one call log line with the purpose "context" (about USD 0.0003)."""
    settings = load("fix10")
    writer = ContextWriter.connect(settings, CallLog(Prices.load()))
    line, call = writer.write(
        "[GB] Rest breaks at work › Rest breaks\n\nWorkers have the right to one "
        "uninterrupted 20-minute rest break during their working day, if they work "
        "more than 6 hours a day.",
        "[GB] Rest breaks at work › Rest breaks\n\nWorkers have the right to one "
        "uninterrupted 20-minute rest break during their working day, if they work "
        "more than 6 hours a day.",
    )
    assert "?" in line and "\n" not in line
    assert call.purpose == "context" and call.output_tokens <= 300


def test_run_saves_each_paid_line(tmp_path, call_log, fake_keys):
    """T-fix10-05 (stop): §2.40: the file is written after each paid line, so a run that stops on a bad reply keeps the lines that were paid before it; a chunks file with a bad line stops with ContextError and its line number."""
    index_dir, lines_dir = tmp_path / "index", tmp_path / "context"
    write_chunks(index_dir / "fix10", CHUNKS)
    client = FakeAnthropic(text="What is my break?")
    writer = writer_with(client, call_log)
    calls = {"count": 0}
    real_write = writer.write

    def write_then_stop(page, chunk):
        calls["count"] += 1
        if calls["count"] == 2:
            raise ContextError("context: the reply has no text")
        return real_write(page, chunk)

    writer.write = write_then_stop
    with pytest.raises(ContextError):
        run("fix10", index_dir=index_dir, lines_dir=lines_dir, writer=writer)
    path = lines_dir / "claude-haiku-5-5.jsonl"
    assert len(path.read_text("utf-8").splitlines()) == 1
    (index_dir / "fix10" / Chunk.FILE).write_text("not json\n", encoding="utf-8")
    with pytest.raises(ContextError, match="line 1"):
        run("fix10", index_dir=index_dir, lines_dir=lines_dir, writer=writer)
