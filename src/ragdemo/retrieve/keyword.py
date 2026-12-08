"""Keyword search for fix3a: BM25 over the chunks of one index, with SQLite FTS5 of
the Python standard library (D-new-libraries-02).

The contract is in ARCHITECTURE.md §2.32.
"""

from __future__ import annotations

import re
import sqlite3
import threading
from collections.abc import Sequence
from typing import ClassVar

from ragdemo.index.chunk import Chunk
from ragdemo.ingest.raw import Region


class KeywordError(Exception):
    """The keyword search cannot run. The text gives the module and the cause."""


class KeywordIndex:
    """An FTS5 table in memory, one row for each chunk, in the order of the chunks.

    The app shares one index between its request threads (card RAG 12.3,
    ARCHITECTURE.md §2.39): the connection allows each thread, and a lock lets one
    search run at a time."""

    WORD: ClassVar[re.Pattern[str]] = re.compile(r"\w+")

    def __init__(self, chunks: Sequence[Chunk]) -> None:
        self.database = sqlite3.connect(":memory:", check_same_thread=False)
        self.lock = threading.Lock()
        self.database.execute(
            "CREATE VIRTUAL TABLE chunks USING fts5(text, region UNINDEXED)"
        )
        self.database.executemany(
            "INSERT INTO chunks (rowid, text, region) VALUES (?, ?, ?)",
            [(row, part.text, part.region) for row, part in enumerate(chunks)],
        )
        self.regions = {part.region for part in chunks}

    @classmethod
    def query(cls, question: str) -> str | None:
        """The FTS5 query of a question: each word in double quotes, joined with
        OR (FTS5 joins plain terms with AND). `None` when the question has no word."""
        words = dict.fromkeys(word.lower() for word in cls.WORD.findall(question))
        return " OR ".join(f'"{word}"' for word in words) or None

    def search(
        self, question: str, count: int, region: Region | None = None
    ) -> list[int]:
        """The rows of the `count` chunks with the best BM25 score for `question`,
        best first; only the chunks of `region` when it is given."""
        if region is not None and None in self.regions:
            raise KeywordError(
                "keyword: a region filter needs chunks with a region "
                "(chunker 'sections')"
            )
        match = self.query(question)
        if match is None:
            return []
        with self.lock:
            rows = self.database.execute(
                "SELECT rowid FROM chunks WHERE chunks MATCH ? "
                "AND (? IS NULL OR region = ?) ORDER BY bm25(chunks), rowid LIMIT ?",
                (match, region, region, count),
            ).fetchall()
        return [row for (row,) in rows]
