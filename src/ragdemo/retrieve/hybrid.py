"""Hybrid search for fix3a: the vector search and the keyword search, merged with
reciprocal rank fusion.

The contract is in ARCHITECTURE.md §2.32.
"""

from __future__ import annotations

from collections.abc import Sequence

from ragdemo.index.embed import Hit
from ragdemo.ingest.raw import Region
from ragdemo.retrieve.keyword import KeywordIndex
from ragdemo.retrieve.vector import Retrieved, VectorRetriever


class HybridRetriever:
    """The top `candidates` of each search, merged: each chunk gets the sum of
    1 / (`fusion_k` + rank) over the lists that hold it (rank 1 is the best)."""

    def __init__(
        self,
        vector: VectorRetriever,
        candidates: int,
        fusion_k: int,
        keyword_texts: Sequence[str] | None = None,
    ) -> None:
        """`keyword_texts`: the search texts of the keyword search (fix10,
        ARCHITECTURE.md §2.40); None: the chunk texts."""
        self.vector = vector
        self.chunks = vector.index.chunks
        self.rows = {part.chunk_id: row for row, part in enumerate(self.chunks)}
        self.keyword = KeywordIndex(self.chunks, keyword_texts)
        self.candidates = candidates
        self.fusion_k = fusion_k

    def retrieve(
        self, question: str, count: int, region: Region | None = None
    ) -> Retrieved:
        """The `count` chunks with the best fused score, best first. Equal scores
        keep the order of the chunks in the index."""
        chunks = self.chunks
        found = self.vector.retrieve(question, self.candidates, region)
        ranked = [
            [self.rows[hit.chunk_id] for hit in found.hits],
            self.keyword.search(question, self.candidates, region),
        ]
        scores: dict[int, float] = {}
        for rank_list in ranked:
            for rank, row in enumerate(rank_list, start=1):
                scores[row] = scores.get(row, 0.0) + 1 / (self.fusion_k + rank)
        best = sorted(scores, key=lambda row: (-scores[row], row))[:count]
        return Retrieved(
            [
                Hit(
                    chunks[row].chunk_id,
                    chunks[row].url,
                    chunks[row].text,
                    scores[row],
                    chunks[row].section,
                )
                for row in best
            ],
            found.calls,
        )
