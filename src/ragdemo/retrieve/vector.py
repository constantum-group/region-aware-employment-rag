"""Baseline retrieval: the top chunks of a question by exact cosine similarity.

No filter and no rerank. The contract is in ARCHITECTURE.md §2.14.
"""

from __future__ import annotations

from typing import NamedTuple

from ragdemo.costs import Call
from ragdemo.index.embed import Embedder, Hit, VectorIndex
from ragdemo.ingest.raw import Region


class Retrieved(NamedTuple):
    """The chunks found for one question, best first, and the API calls that
    embedded the question (none when its vector was in the cache)."""

    hits: list[Hit]
    calls: list[Call]


class VectorRetriever:
    """Finds the chunks of one index that are nearest to a question."""

    def __init__(self, index: VectorIndex, embedder: Embedder) -> None:
        self.index = index
        self.embedder = embedder

    def retrieve(
        self, question: str, count: int, region: Region | None = None
    ) -> Retrieved:
        """The `count` chunks nearest to `question`, only of `region` when it is
        given. The question embedding uses the same model, cache and call log as
        the index."""
        embedded = self.embedder.embed([question])
        return Retrieved(
            self.index.search(embedded.vectors[0], count, region), embedded.calls
        )
