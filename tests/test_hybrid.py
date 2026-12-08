from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest
from fake_clients import FakeOpenAI, vector_of

from ragdemo.costs import CallLog, Prices
from ragdemo.index.chunk import Chunk
from ragdemo.index.embed import Embedder, VectorIndex
from ragdemo.retrieve.hybrid import HybridRetriever
from ragdemo.retrieve.keyword import KeywordError, KeywordIndex
from ragdemo.retrieve.vector import VectorRetriever
from ragdemo.settings import load_config

TEXTS = [
    ("GB", "Rest breaks at work: a worker gets one 20-minute rest break."),
    ("NI", "Rest breaks in Northern Ireland: the same 20-minute break."),
    ("GB", "Holiday pay is calculated from your average weekly pay."),
    ("NI", "Sunday work: a shop worker can opt out with three months' notice."),
    ("GB", "Jury service: your employer can decide if it pays you."),
]


def chunks_of(texts, with_region=True):
    return [
        Chunk(
            f"https://example/{n}#chunk-000",
            f"https://example/{n}",
            text,
            *(("T", f"https://example/{n}#a", region) if with_region else ()),
        )
        for n, (region, text) in enumerate(texts)
    ]


@pytest.mark.parametrize(
    ("question", "query"),
    [
        (
            "How long is my rest break?",
            '"how" OR "long" OR "is" OR "my" OR "rest" OR "break"',
        ),
        ('Is a "rest break" paid?', '"is" OR "a" OR "rest" OR "break" OR "paid"'),
        (
            "Part-time AND full-time NEAR OR",
            '"part" OR "time" OR "and" OR "full" OR "near" OR "or"',
        ),
        ("?!", None),
    ],
)
def test_query(question, query):
    """T-fix3a-02: D-new-libraries-02 weak point and owner note: each word is quoted and the words are joined with OR, so quotes, hyphens and the words AND, OR, NEAR are plain words; a question with no word gives no query."""
    assert KeywordIndex.query(question) == query


def test_keyword_search():
    """T-fix3a-03: card RAG 7.3 "BM25 index over the same chunks": the chunks that hold the words, best BM25 first; the region filter keeps only that region; no word gives no row."""
    index = KeywordIndex(chunks_of(TEXTS))
    rows = index.search("Sunday shop worker notice", 3)
    assert rows[0] == 3
    assert index.search("rest break", 5, "NI") == [1]
    assert set(index.search("rest break", 5)) == {0, 1}
    assert index.search("?!", 5) == []
    assert index.search("rest break", 1) in ([0], [1])


def test_keyword_region_needs_regions():
    """T-fix3a-04: §2.32: a region filter on chunks with no region stops with the module and the cause."""
    index = KeywordIndex(chunks_of(TEXTS, with_region=False))
    with pytest.raises(
        KeywordError, match="keyword: a region filter needs chunks with a region"
    ):
        index.search("rest", 4, "GB")


def test_fusion(tmp_path):
    """T-fix3a-05: card RAG 7.3 "merge with reciprocal rank fusion (k=60)": each chunk gets the sum of 1 / (60 + rank) of the two lists; the result is in score order, at most `count` chunks, with the same calls as the vector search."""
    chunks = chunks_of(TEXTS)
    config = load_config("fix3a")
    index = VectorIndex(
        chunks, np.array([vector_of(part.text) for part in chunks], dtype=np.float32)
    )
    vector = VectorRetriever(
        index,
        Embedder(
            FakeOpenAI(), config, CallLog(Prices.load(), tmp_path / "calls.jsonl")
        ),
    )
    hybrid = HybridRetriever(vector, 20, 60)
    question = "Can a shop worker opt out of Sunday work?"
    found = hybrid.retrieve(question, 3)

    vector_rows = [
        int(hit.chunk_id.split("/")[-1][0])
        for hit in vector.retrieve(question, 20).hits
    ]
    keyword_rows = KeywordIndex(chunks).search(question, 20)
    expected = {}
    for ranked in (vector_rows, keyword_rows):
        for rank, row in enumerate(ranked, start=1):
            expected[row] = expected.get(row, 0) + 1 / (60 + rank)
    best = sorted(expected, key=lambda row: (-expected[row], row))[:3]

    assert [hit.chunk_id for hit in found.hits] == [
        chunks[row].chunk_id for row in best
    ]
    assert [hit.score for hit in found.hits] == pytest.approx(
        [expected[row] for row in best]
    )
    assert [hit.section for hit in found.hits] == [chunks[row].section for row in best]
    assert len(found.calls) == 1


def test_fusion_keeps_the_region_filter(tmp_path):
    """T-fix3a-06: card RAG 7.3 "keep region filter": with a region, both searches give only chunks of that region."""
    chunks = chunks_of(TEXTS)
    config = load_config("fix3a")
    index = VectorIndex(
        chunks, np.array([vector_of(part.text) for part in chunks], dtype=np.float32)
    )
    vector = VectorRetriever(
        index,
        Embedder(
            FakeOpenAI(), config, CallLog(Prices.load(), tmp_path / "calls.jsonl")
        ),
    )
    found = HybridRetriever(vector, 20, 60).retrieve("rest break", 5, "NI")
    assert {hit.chunk_id for hit in found.hits} == {
        chunks[1].chunk_id,
        chunks[3].chunk_id,
    }


def test_keyword_search_from_other_threads():
    """T-fix3a-10: card RAG 12.3, ARCHITECTURE.md §2.32 and §2.39: the app shares
    one index between its request threads; a search in a thread that did not make
    the index, and 8 searches at the same time, give the rows of a search in the
    thread that made it."""
    index = KeywordIndex(chunks_of(TEXTS))
    expected = index.search("Sunday shop worker notice", 3)
    with ThreadPoolExecutor(max_workers=8) as pool:
        found = list(
            pool.map(lambda _: index.search("Sunday shop worker notice", 3), range(8))
        )
    assert found == [expected] * 8


def test_keyword_search_of_search_texts(tmp_path):
    """T-fix10-09: card RAG 12.8, ARCHITECTURE.md §2.32 and §2.40: with search texts, the keyword index finds a chunk by a word that is only in its search line; the hits of the hybrid search keep the chunk text (the answer and the sources do not get the line); a count of texts that is not the count of chunks stops with KeywordError."""
    chunks = chunks_of(TEXTS)
    texts = [part.text for part in chunks]
    texts[4] += "\n\nCan I get paid when I am called for a jury?"
    assert KeywordIndex(chunks).search("called", 5) == []
    assert KeywordIndex(chunks, texts).search("called", 5) == [4]
    index = VectorIndex(
        chunks, np.array([vector_of(part.text) for part in chunks], dtype=np.float32)
    )
    vector = VectorRetriever(
        index,
        Embedder(
            FakeOpenAI(),
            load_config("fix3a"),
            CallLog(Prices.load(), tmp_path / "calls.jsonl"),
        ),
    )
    found = HybridRetriever(vector, 20, 60, texts).retrieve("called", 5)
    assert chunks[4].chunk_id in [hit.chunk_id for hit in found.hits]
    assert {hit.text for hit in found.hits} <= {part.text for part in chunks}
    with pytest.raises(KeywordError, match="keyword: 4 search texts for 5 chunks"):
        KeywordIndex(chunks, texts[:4])
