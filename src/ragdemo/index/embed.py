"""Baseline index: the embedding of each chunk of one version, with a disk cache.

Usage: uv run --locked python -m ragdemo.index.embed VERSION

The contract is in ARCHITECTURE.md §2.13.
"""

from __future__ import annotations

import io
import json
import logging
import sys
import threading
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar, NamedTuple

import numpy as np
from openai import OpenAI
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ragdemo.command import USAGE_EXIT_CODE, run_command
from ragdemo.costs import Call, CallLog, CostsError, Prices
from ragdemo.files import REPO_ROOT, problems, sha256, write_atomic
from ragdemo.index.chunk import Chunk
from ragdemo.index.context import ContextError, SearchLines
from ragdemo.ingest.raw import Region
from ragdemo.settings import PipelineConfig, Settings, SettingsError, load


class EmbedError(Exception):
    """The index files are missing, wrong or old, or a response does not agree
    with the request. The text gives the module and the cause."""


class Embedded(NamedTuple):
    """The vectors of some texts, in the order of the texts, the API calls that
    made the vectors that were not in the cache, and the number of texts that
    were in the cache."""

    vectors: np.ndarray
    calls: list[Call]
    hits: int


class Embedder:
    """Embeds texts with the embedding model of one config. A vector that is in
    the cache costs no call."""

    FOLDER: ClassVar[Path] = REPO_ROOT / "cache" / "embeddings"
    # The cache file of a text has one temporary name (`write_atomic`), and the
    # versions of the app embed the same new question in two threads at the same
    # time (side by side). The lock lets one write run at a time (card RAG 12.3).
    WRITE_LOCK: ClassVar[threading.Lock] = threading.Lock()

    def __init__(self, client: Any, config: PipelineConfig, call_log: CallLog) -> None:
        self.client = client
        self.model = config.embedding_model
        self.batch_size = config.embedding_batch_size
        self.call_log = call_log

    @classmethod
    def connect(cls, settings: Settings, call_log: CallLog) -> Embedder:
        """An embedder with the OpenAI client of `settings`: no retry, a named
        timeout (RULES.md §7)."""
        client = OpenAI(
            api_key=settings.openai_api_key,
            max_retries=settings.config.api_max_retries,
            timeout=settings.config.api_timeout_seconds,
        )
        return cls(client, settings.config, call_log)

    def embed(self, texts: Sequence[str]) -> Embedded:
        """The vector of each text. The texts that are not in the cache go to the
        API in batches of `batch_size`, one call log line for each request."""
        vectors = {text: self._cached(text) for text in texts}
        missing = [text for text, vector in vectors.items() if vector is None]
        hits = sum(vectors[text] is not None for text in texts)
        calls = []
        for start in range(0, len(missing), self.batch_size):
            batch = missing[start : start + self.batch_size]
            call, found = self._request(batch)
            calls.append(call)
            for text, vector in zip(batch, found, strict=True):
                self._store(text, vector)
                vectors[text] = vector
        return Embedded(np.stack([vectors[text] for text in texts]), calls, hits)

    def _path(self, text: str) -> Path:
        key = sha256(f"{self.model}\n{text}".encode())
        return self.FOLDER / f"{key}.npy"

    def _cached(self, text: str) -> np.ndarray | None:
        path = self._path(text)
        return np.load(path) if path.is_file() else None

    def _store(self, text: str, vector: np.ndarray) -> None:
        buffer = io.BytesIO()
        np.save(buffer, vector)
        with self.WRITE_LOCK:
            self.FOLDER.mkdir(parents=True, exist_ok=True)
            write_atomic(self._path(text), buffer.getvalue())

    def _request(self, batch: list[str]) -> tuple[Call, list[np.ndarray]]:
        start = time.perf_counter()
        response = self.client.embeddings.create(model=self.model, input=batch)
        latency = round((time.perf_counter() - start) * 1000)
        call = self.call_log.record(
            "embed", self.model, response.usage.prompt_tokens, 0, latency
        )
        items = sorted(response.data, key=lambda item: item.index)
        if [item.index for item in items] != list(range(len(batch))):
            raise EmbedError(
                f"embed: {len(batch)} texts sent, but the response has the "
                f"indexes {[item.index for item in items]}"
            )
        return call, [np.asarray(item.embedding, dtype=np.float32) for item in items]


class Hit(NamedTuple):
    """One chunk that a search found, with its cosine similarity."""

    chunk_id: str
    url: str
    text: str
    score: float
    section: str | None = None


class IndexMetadata(BaseModel):
    """`index.json`: the model of the vectors and the chunks that they belong to."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    embedding_model: str = Field(min_length=1)
    chunks_sha256: str = Field(min_length=64, max_length=64)
    chunks: int = Field(ge=0)
    # Only an index of search texts (fix10, §2.40) has this key; the files of the
    # other versions do not change.
    search_sha256: str | None = Field(default=None, min_length=64, max_length=64)


def texts_sha256(texts: Sequence[str] | None) -> str | None:
    """The sha256 of the search texts of an index, or None for the chunk texts."""
    if texts is None:
        return None
    return sha256(json.dumps(list(texts), ensure_ascii=False).encode("utf-8"))


@dataclass(frozen=True)
class VectorIndex:
    """The chunks of one version and their vectors, row for row."""

    VECTORS: ClassVar[str] = "vectors.npy"
    METADATA: ClassVar[str] = "index.json"

    chunks: list[Chunk]
    vectors: np.ndarray

    @classmethod
    def build(
        cls, folder: Path, embedder: Embedder, search: SearchLines | None = None
    ) -> tuple[VectorIndex, Embedded]:
        """Embed each chunk of `folder/chunks.jsonl` and write the index next to it.
        With `search` lines for the vector search (fix10, §2.40), the vector of a
        chunk is the vector of its search text; the chunks keep their text."""
        data = cls._chunks_bytes(folder)
        chunks = cls._parse(data)
        texts = search.texts(chunks, "vector") if search is not None else None
        embedded = embedder.embed(
            texts if texts is not None else [part.text for part in chunks]
        )
        buffer = io.BytesIO()
        np.save(buffer, embedded.vectors)
        metadata = IndexMetadata(
            embedding_model=embedder.model,
            chunks_sha256=sha256(data),
            chunks=len(chunks),
            search_sha256=texts_sha256(texts),
        )
        write_atomic(folder / cls.VECTORS, buffer.getvalue())
        write_atomic(
            folder / cls.METADATA,
            metadata.model_dump_json(indent=2, exclude_none=True).encode("utf-8"),
        )
        return cls(chunks, embedded.vectors), embedded

    @classmethod
    def load(
        cls, folder: Path, model: str, search: SearchLines | None = None
    ) -> VectorIndex:
        """The index of `folder`. A wrong `index.json`, an index of a different
        model, an index that is older than `chunks.jsonl`, or an index of other
        search texts than those of `search` raises `EmbedError`."""
        data = cls._chunks_bytes(folder)
        metadata = cls._metadata(folder)
        chunks = cls._parse(data)
        if metadata.embedding_model != model:
            raise EmbedError(
                f"embed: the index in {folder} has the model "
                f"{metadata.embedding_model!r}, not {model!r}: run make index "
                f"VERSION={folder.name}"
            )
        if metadata.chunks_sha256 != sha256(data):
            raise EmbedError(
                f"embed: the index in {folder} is older than {Chunk.FILE}: "
                f"run make index VERSION={folder.name}"
            )
        texts = search.texts(chunks, "vector") if search is not None else None
        if metadata.search_sha256 != texts_sha256(texts):
            raise EmbedError(
                f"embed: the index in {folder} was built from other search texts "
                f"than the search lines of the config: run make index "
                f"VERSION={folder.name}"
            )
        return cls(chunks, np.load(folder / cls.VECTORS))

    def search(
        self, vector: np.ndarray, count: int, region: Region | None = None
    ) -> list[Hit]:
        """The `count` chunks with the highest cosine similarity to `vector`,
        highest first. Exact search over each chunk (D-new-libraries-01). With a
        `region`, only the chunks of that region (fix2, ARCHITECTURE.md §2.31)."""
        norms = np.linalg.norm(self.vectors, axis=1) * np.linalg.norm(vector)
        if not np.all(norms > 0):
            raise EmbedError("embed: a vector of length 0 has no cosine similarity")
        scores = (self.vectors @ vector) / norms
        rows = np.arange(len(self.chunks))
        if region is not None:
            if any(part.region is None for part in self.chunks):
                raise EmbedError(
                    "embed: a region filter needs chunks with a region "
                    "(chunker 'sections')"
                )
            rows = rows[[part.region == region for part in self.chunks]]
        best = rows[np.argsort(-scores[rows], kind="stable")][:count]
        return [
            Hit(
                self.chunks[row].chunk_id,
                self.chunks[row].url,
                self.chunks[row].text,
                float(scores[row]),
                self.chunks[row].section,
            )
            for row in best
        ]

    @classmethod
    def _metadata(cls, folder: Path) -> IndexMetadata:
        path = folder / cls.METADATA
        if not path.is_file() or not (folder / cls.VECTORS).is_file():
            raise EmbedError(
                f"embed: no index in {folder}: run make index VERSION={folder.name}"
            )
        try:
            return IndexMetadata.model_validate_json(path.read_bytes())
        except ValidationError as cause:
            raise EmbedError(f"embed: {path}: {problems(cause)}") from cause

    @staticmethod
    def _chunks_bytes(folder: Path) -> bytes:
        path = folder / Chunk.FILE
        if not path.is_file():
            raise EmbedError(
                f"embed: {path} not found: run make chunk VERSION={folder.name}"
            )
        return path.read_bytes()

    @staticmethod
    def _parse(data: bytes) -> list[Chunk]:
        return [Chunk(**json.loads(line)) for line in data.decode("utf-8").splitlines()]


def run(version: str, *, index_dir: Path = Chunk.FOLDER) -> Path:
    """Build the index of `version` from its chunks. Return the folder."""
    settings = load(version)
    call_log = CallLog(Prices.load())
    folder = index_dir / version
    index, embedded = VectorIndex.build(
        folder, Embedder.connect(settings, call_log), SearchLines.of(settings.config)
    )
    logging.getLogger(__name__).info(
        "embed: %s: %d chunks, %d cache hits, %d API calls, %d tokens, USD %.6f, "
        "written to %s",
        version,
        len(index.chunks),
        embedded.hits,
        len(embedded.calls),
        sum(call.input_tokens for call in embedded.calls),
        sum(call.cost_usd for call in embedded.calls),
        folder,
    )
    return folder


def main(arguments: list[str]) -> int:
    usage = "usage: uv run --locked python -m ragdemo.index.embed VERSION"
    if len(arguments) != 1:
        print(usage, file=sys.stderr)
        return USAGE_EXIT_CODE
    return run_command(
        [],
        usage,
        lambda: run(arguments[0]),
        (EmbedError, SettingsError, CostsError, ContextError),
        logging.getLogger(__name__),
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
