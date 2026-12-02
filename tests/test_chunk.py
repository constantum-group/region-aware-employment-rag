import csv
import json
import logging

import pytest
import tiktoken

from ragdemo.files import REPO_ROOT
from ragdemo.index import chunk
from ragdemo.index.chunk import (
    Chunk,
    ChunkError,
    chunk_page,
    main,
    page_text,
    run,
    split_text,
    tokenizer,
)


@pytest.fixture
def url():
    return "https://www.gov.uk/holiday-entitlement-rights"


@pytest.fixture(scope="module")
def encoding():
    return tiktoken.encoding_for_model("text-embedding-3-small")


@pytest.fixture(scope="module")
def long_text():
    sentences = [
        f"Rule {n}: a worker in Belfast gets £{n}.50 for each of {n} days – see the ‘guide’."
        for n in range(400)
    ]
    return " ".join(sentences)


def positions(text, chunks):
    found = []
    start = 0
    for part in chunks:
        index = text.find(part, start)
        assert index >= 0
        found.append(index)
        start = index + 1
    return found


def test_sizes_within_bounds(encoding, long_text):
    """T-chunk-01: card RAG 4.2, chunks of about 1,000 tokens."""
    chunks = split_text(long_text, encoding, 1000, 100)
    sizes = [len(encoding.encode(part)) for part in chunks]
    assert len(chunks) > 3
    assert all(size <= 1000 for size in sizes)
    assert all(size >= 990 for size in sizes[:-1])
    assert 0 < sizes[-1] <= 1000


def test_no_text_lost(encoding, long_text):
    """T-chunk-02: card RAG 4.2, no text lost: the chunks cover the text in order, with no gap."""
    chunks = split_text(long_text, encoding, 1000, 100)
    found = positions(long_text, chunks)
    assert found[0] == 0
    for index, part, following in zip(found, chunks, found[1:], strict=False):
        assert index < following <= index + len(part)
    assert found[-1] + len(chunks[-1]) == len(long_text)
    assert "�" not in "".join(chunks)


def test_overlap(encoding, long_text):
    """T-chunk-03: card RAG 4.2, 100-token overlap between two chunks that follow each other."""
    chunks = split_text(long_text, encoding, 1000, 100)
    found = positions(long_text, chunks)
    for index, part, following in zip(found, chunks, found[1:], strict=False):
        shared = long_text[following : index + len(part)]
        assert 95 <= len(encoding.encode(shared)) <= 105


def test_short_text_is_one_chunk(encoding):
    """T-chunk-04: chunker contract (§2.11), a page shorter than one chunk gives one chunk with all its text."""
    assert split_text("A short page.", encoding, 1000, 100) == ["A short page."]


def test_page_text_has_no_headings():
    """T-chunk-05: card RAG 4.2, the section texts of a page are joined as plain text, with no headings."""
    assert (
        page_text(["First part.", "", "Second part."]) == "First part.\n\nSecond part."
    )


def test_deterministic_ids(url, encoding, long_text):
    """T-chunk-06: card RAG 4.2, deterministic ids and the baseline chunk record."""
    first = chunk_page(url, [long_text], encoding, 1000, 100)
    second = chunk_page(url, [long_text], encoding, 1000, 100)
    assert first == second
    assert [part.chunk_id for part in first] == [
        f"{url}#chunk-{n:03d}" for n in range(len(first))
    ]
    assert first[0].to_json() == {
        "chunk_id": f"{url}#chunk-000",
        "url": url,
        "text": first[0].text,
    }
    assert isinstance(first[0], Chunk)


def test_page_with_no_text(url, encoding):
    """T-chunk-07: chunker contract, a page with no text stops the run with the module and the URL."""
    with pytest.raises(ChunkError, match=f"chunk: {url}: the page has no text"):
        chunk_page(url, [""], encoding, 1000, 100)


def test_run_writes_chunks_of_corpus(tmp_path, encoding):
    """T-chunk-08: card RAG 4.2 and RULES.md §6 step 4, `make chunk VERSION=baseline` writes chunks.jsonl for corpus-v1."""
    path = run("baseline", index_dir=tmp_path)
    assert path == tmp_path / "baseline" / "chunks.jsonl"
    data = path.read_bytes()
    records = [json.loads(line) for line in data.decode("utf-8").splitlines()]

    with (REPO_ROOT / "data" / "manifest.csv").open(
        encoding="utf-8", newline=""
    ) as file:
        urls = [row["url"] for row in csv.DictReader(file)]
    assert all(set(record) == {"chunk_id", "url", "text"} for record in records)
    assert [
        record["url"] for record in records if record["chunk_id"].endswith("#chunk-000")
    ] == urls
    assert len({record["chunk_id"] for record in records}) == len(records)
    assert all(len(encoding.encode(record["text"])) <= 1000 for record in records)
    assert run("baseline", index_dir=tmp_path).read_bytes() == data


def test_command(tmp_path, caplog, capsys):
    """T-chunk-09: chunker contract, the command and its exit codes."""
    caplog.set_level(logging.INFO, logger=chunk.__name__)
    assert main(["baseline"], index_dir=tmp_path) == 0
    assert "chunk: baseline: 44 pages, " in caplog.text

    assert main([]) == 2
    assert main(["baseline", "fixed"]) == 2
    assert Chunk.USAGE in capsys.readouterr().err
    assert main(["fix9"], index_dir=tmp_path) == 1
    assert "settings: no config for version 'fix9'" in caplog.text


def test_unknown_embedding_model():
    """T-chunk-10: chunker contract (§2.11), an embedding model with no tokenizer stops the run with the module and the model."""
    with pytest.raises(
        ChunkError, match="chunk: no tokenizer for the embedding model 'no-such-model'"
    ):
        tokenizer("no-such-model")
