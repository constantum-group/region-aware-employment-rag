import json

import numpy as np
import pytest
from fake_clients import FakeOpenAI, vector_of

from ragdemo.costs import CallLog, Prices
from ragdemo.index import chunk, embed
from ragdemo.index.context import ContextLines, SearchLines
from ragdemo.index.embed import Embedder, EmbedError, VectorIndex, main
from ragdemo.settings import Settings, load_config

MODEL = "text-embedding-3-small"


@pytest.fixture
def call_log(tmp_path):
    return CallLog(Prices.load(), tmp_path / "calls.jsonl")


def make_embedder(client, call_log, model=MODEL):
    """An embedder with the baseline config, batch size 2 and `model`."""
    changes = {"embedding_batch_size": 2, "embedding_model": model}
    return Embedder(
        client, load_config("baseline").model_copy(update=changes), call_log
    )


def logged(call_log):
    return [json.loads(line) for line in call_log.path.read_text("utf-8").splitlines()]


@pytest.fixture
def chunk_folder(tmp_path):
    folder = tmp_path / "index" / "baseline"
    folder.mkdir(parents=True)
    lines = [
        {
            "chunk_id": f"https://www.gov.uk/a#chunk-{n:03d}",
            "url": "https://www.gov.uk/a",
            "text": f"Text {n}.",
        }
        for n in range(3)
    ]
    (folder / "chunks.jsonl").write_text(
        "".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8"
    )
    return folder


def test_texts_go_in_batches_with_one_log_line_each(call_log):
    """T-embed-01: card RAG 4.3, ARCHITECTURE.md §2.13: the texts go to the API in
    batches of embedding_batch_size; each request is one call log line with the
    purpose 'embed' and its tokens; the vectors are in the order of the texts."""
    client = FakeOpenAI()
    texts = ["one", "two", "three", "two"]
    embedded = make_embedder(client, call_log).embed(texts)
    assert client.requests == [["one", "two"], ["three"]]
    assert [
        (line["purpose"], line["model"], line["input_tokens"])
        for line in logged(call_log)
    ] == [
        ("embed", MODEL, 20),
        ("embed", MODEL, 10),
    ]
    assert len(embedded.calls) == 2 and embedded.hits == 0
    assert embedded.vectors.shape == (4, 8)
    np.testing.assert_array_equal(embedded.vectors[1], embedded.vectors[3])
    np.testing.assert_array_equal(embedded.vectors[2], vector_of("three"))


def test_second_run_uses_the_cache(call_log):
    """T-embed-02: card RAG 4.3 "Done when" (a second run costs about 0): a text
    that was embedded before with the same model makes no API call and no log
    line; the hits count each input text; a different model is a different
    cache key."""
    make_embedder(FakeOpenAI(), call_log).embed(["one", "two"])
    client = FakeOpenAI()
    again = make_embedder(client, call_log).embed(["two", "one"])
    assert client.requests == [] and again.calls == [] and again.hits == 2
    assert len(logged(call_log)) == 1
    assert make_embedder(client, call_log).embed(["one", "one"]).hits == 2
    other = make_embedder(client, call_log, "other-model")
    with pytest.raises(Exception, match="not in the price table"):
        other.embed(["one"])
    assert client.requests == [["one"]]


def test_index_is_written_and_loaded(call_log, chunk_folder):
    """T-embed-03: ARCHITECTURE.md §2.13: build writes vectors.npy and index.json
    next to chunks.jsonl; load gives the same chunks and vectors, row for row."""
    built, embedded = VectorIndex.build(
        chunk_folder, make_embedder(FakeOpenAI(), call_log)
    )
    assert {path.name for path in chunk_folder.iterdir()} == {
        "chunks.jsonl",
        "vectors.npy",
        "index.json",
    }
    loaded = VectorIndex.load(chunk_folder, MODEL)
    assert [part.chunk_id for part in loaded.chunks] == [
        part.chunk_id for part in built.chunks
    ]
    np.testing.assert_array_equal(loaded.vectors, embedded.vectors)
    assert json.loads((chunk_folder / "index.json").read_text("utf-8"))["chunks"] == 3


def test_missing_or_old_index_fails(tmp_path, call_log, chunk_folder):
    """T-embed-04: ARCHITECTURE.md §2.13: no chunks, no index, an index of a
    different model, or an index older than chunks.jsonl raises EmbedError that
    gives the make command to run; a wrong index.json raises EmbedError with the
    key."""
    with pytest.raises(EmbedError, match="run make chunk VERSION=empty"):
        VectorIndex.load(tmp_path / "empty", MODEL)
    with pytest.raises(EmbedError, match="run make index VERSION=baseline"):
        VectorIndex.load(chunk_folder, MODEL)
    VectorIndex.build(chunk_folder, make_embedder(FakeOpenAI(), call_log))
    with pytest.raises(EmbedError, match="has the model"):
        VectorIndex.load(chunk_folder, "other-model")
    with (chunk_folder / "chunks.jsonl").open("a", encoding="utf-8") as file:
        file.write(
            json.dumps({"chunk_id": "x#chunk-000", "url": "x", "text": "New."}) + "\n"
        )
    with pytest.raises(EmbedError, match="older than chunks.jsonl"):
        VectorIndex.load(chunk_folder, MODEL)
    (chunk_folder / "index.json").write_text('{"chunks": 3}', encoding="utf-8")
    with pytest.raises(EmbedError, match="index.json: embedding_model"):
        VectorIndex.load(chunk_folder, MODEL)


def test_response_with_missing_vectors_fails(call_log):
    """T-embed-05: ARCHITECTURE.md §2.13: a response that does not have one vector
    for each text sent raises EmbedError; the paid call is still in the log."""
    client = FakeOpenAI()
    create = client.embeddings.create

    def one_vector_short(**request):
        response = create(**request)
        response.data.pop()
        return response

    client.embeddings.create = one_vector_short
    with pytest.raises(EmbedError, match="2 texts sent"):
        make_embedder(client, call_log).embed(["one", "two"])
    assert len(logged(call_log)) == 1


def test_client_has_no_retry_and_a_named_timeout(call_log):
    """T-embed-06: RULES.md §7, D-new-libraries-06: the OpenAI client of the
    embedder has max_retries 0 and the timeout api_timeout_seconds of the config."""
    config = load_config("baseline")
    settings = Settings(
        "baseline", None, config, "sk-test-openai-not-a-real-key", "sk-ant-test"
    )
    embedder = Embedder.connect(settings, call_log)
    assert embedder.client.max_retries == 0 == config.api_max_retries
    assert embedder.client.timeout == config.api_timeout_seconds
    assert (embedder.model, embedder.batch_size) == (MODEL, config.embedding_batch_size)


@pytest.mark.parametrize("arguments", [[], ["baseline", "fixed"]])
def test_command_needs_one_version(arguments, capsys):
    """T-embed-07: ARCHITECTURE.md §2.13: no version or more than one version prints
    the usage on stderr and exits with code 2."""
    assert main(arguments) == 2
    assert "usage:" in capsys.readouterr().err


@pytest.mark.model
def test_baseline_index_builds_and_second_run_costs_nothing(caplog):
    """T-embed-08 (model): card RAG 4.3 "Done when": the baseline index of corpus-v1
    builds with real API calls; a second run makes no API call (all cache hits)."""
    caplog.set_level("INFO")
    chunk.run("baseline")
    embed.run("baseline")
    caplog.clear()
    folder = embed.run("baseline")
    index = VectorIndex.load(folder, MODEL)
    assert index.vectors.shape == (len(index.chunks), 1536)
    assert f"{len(index.chunks)} cache hits, 0 API calls" in caplog.text


def test_index_of_search_texts(tmp_path, call_log, chunk_folder):
    """T-fix10-08: card RAG 12.8, ARCHITECTURE.md §2.13 and §2.40: with search lines for the vector search, build embeds the search texts (the chunk text, an empty line, the line), the chunks keep their text, and index.json has the sha256 of the search texts; load needs the same search texts, so an index of the chunk texts, of other lines or of no lines raises EmbedError; an index of the chunk texts has no search_sha256 key (the files of the other versions do not change)."""
    VectorIndex.build(chunk_folder, make_embedder(FakeOpenAI(), call_log))
    assert "search_sha256" not in json.loads((chunk_folder / "index.json").read_text())
    chunks = VectorIndex._parse((chunk_folder / "chunks.jsonl").read_bytes())
    lines = ContextLines.load("claude-haiku-5-5", "a" * 64, tmp_path / "context")
    for part in chunks:
        lines.add(part, f"Question about {part.text}")
    search = SearchLines(lines, "vector")
    with pytest.raises(EmbedError, match="other search texts"):
        VectorIndex.load(chunk_folder, MODEL, search)

    client = FakeOpenAI()
    built, embedded = VectorIndex.build(
        chunk_folder, make_embedder(client, call_log), search
    )
    assert [text for request in client.requests for text in request] == [
        "Text 0.\n\nQuestion about Text 0.",
        "Text 1.\n\nQuestion about Text 1.",
        "Text 2.\n\nQuestion about Text 2.",
    ]
    assert [part.text for part in built.chunks] == ["Text 0.", "Text 1.", "Text 2."]
    assert (
        len(json.loads((chunk_folder / "index.json").read_text())["search_sha256"])
        == 64
    )
    loaded = VectorIndex.load(chunk_folder, MODEL, search)
    np.testing.assert_array_equal(loaded.vectors, embedded.vectors)
    np.testing.assert_array_equal(
        loaded.vectors[0], vector_of("Text 0.\n\nQuestion about Text 0.")
    )
    with pytest.raises(EmbedError, match="other search texts"):
        VectorIndex.load(chunk_folder, MODEL)
    lines.add(chunks[0], "Another line.")
    with pytest.raises(EmbedError, match="other search texts"):
        VectorIndex.load(chunk_folder, MODEL, search)
    keyword_only = SearchLines(lines, "keyword")
    with pytest.raises(EmbedError, match="other search texts"):
        VectorIndex.load(chunk_folder, MODEL, keyword_only)
