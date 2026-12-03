import json

import numpy as np
import pytest
from fake_clients import FakeOpenAI

from ragdemo.costs import CallLog, Prices
from ragdemo.files import REPO_ROOT
from ragdemo.index.chunk import Chunk
from ragdemo.index.embed import Embedder, EmbedError, VectorIndex
from ragdemo.retrieve.vector import VectorRetriever
from ragdemo.settings import load, load_config

MODEL = "text-embedding-3-small"


@pytest.fixture
def retriever(tmp_path):
    chunks = [
        Chunk(
            f"https://www.gov.uk/{name}#chunk-000", f"https://www.gov.uk/{name}", name
        )
        for name in ("east", "north", "north-east")
    ]
    vectors = np.array([[1.0, 0.0], [0.0, 2.0], [3.0, 3.0]], dtype=np.float32)
    client = FakeOpenAI({"Which way is up?": [0.1, 1.0]})
    log = CallLog(Prices.load(), tmp_path / "calls.jsonl")
    return VectorRetriever(
        VectorIndex(chunks, vectors), Embedder(client, load_config("baseline"), log)
    )


def test_nearest_chunks_by_cosine(retriever):
    """T-retrieve-01: card RAG 4.4, D-new-libraries-01: retrieve gives the k chunks
    with the highest cosine similarity, best first, with chunk_id, url, text and
    score; the length of a vector does not change its score."""
    retrieved = retriever.retrieve("Which way is up?", 2)
    assert [hit.text for hit in retrieved.hits] == ["north", "north-east"]
    assert retrieved.hits[0].url == "https://www.gov.uk/north"
    assert retrieved.hits[0].chunk_id == "https://www.gov.uk/north#chunk-000"
    expected = (0.1 * 3 + 1.0 * 3) / (np.hypot(0.1, 1.0) * np.hypot(3, 3))
    assert retrieved.hits[1].score == pytest.approx(expected, rel=1e-6)
    assert len(retriever.retrieve("Which way is up?", 4).hits) == 3


def test_question_embedding_is_logged_and_cached(retriever):
    """T-retrieve-02: card RAG 4.4: the question embedding is one 'embed' call in
    the call log; the same question again uses the cache (no call)."""
    first = retriever.retrieve("Which way is up?", 1)
    second = retriever.retrieve("Which way is up?", 1)
    assert [call.purpose for call in first.calls] == ["embed"] and second.calls == []
    assert len(retriever.embedder.call_log.path.read_text("utf-8").splitlines()) == 1


def test_vector_of_length_zero_fails(retriever):
    """T-retrieve-04: ARCHITECTURE.md §2.14, RULES.md §7: a question vector of
    length 0 has no cosine similarity and raises EmbedError (no silent NaN)."""
    retriever.embedder.client.vectors["Nothing?"] = [0.0, 0.0]
    with pytest.raises(EmbedError, match="length 0"):
        retriever.retrieve("Nothing?", 1)


def dev_questions(count):
    lines = (REPO_ROOT / "questions" / "dev.jsonl").read_text("utf-8").splitlines()
    return [json.loads(line)["question"] for line in lines[:count]]


@pytest.mark.model
def test_four_chunks_for_each_dev_question():
    """T-retrieve-03 (model): card RAG 4.4 "Done when": retrieve gives 4 chunks for
    each of 3 dev questions on the baseline index (make index VERSION=baseline)."""
    settings = load("baseline")
    log = CallLog(Prices.load())
    index = VectorIndex.load(Chunk.FOLDER / "baseline", settings.config.embedding_model)
    retriever = VectorRetriever(index, Embedder.connect(settings, log))
    for question in dev_questions(3):
        hits = retriever.retrieve(question, settings.config.top_k).hits
        assert len(hits) == 4
        assert [hit.score for hit in hits] == sorted(
            (hit.score for hit in hits), reverse=True
        )
