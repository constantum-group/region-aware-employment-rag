"""Baseline chunker: the text of each page of `corpus-v1` in fixed windows of tokens,
with an overlap.

Usage: uv run --locked python -m ragdemo.index.chunk VERSION

The contract is in ARCHITECTURE.md §2.11.
"""

from __future__ import annotations

import json
import logging
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, ClassVar

import tiktoken

from ragdemo.command import USAGE_EXIT_CODE, run_command
from ragdemo.eval.questions import QuestionsError, load_corpus
from ragdemo.files import REPO_ROOT, write_atomic
from ragdemo.settings import SettingsError, load_config


class ChunkError(Exception):
    """A page has no text. The text gives the module and the page."""


@dataclass(frozen=True)
class Chunk:
    """One baseline chunk (ARCHITECTURE.md §3): no title, no section, no region."""

    FOLDER: ClassVar[Path] = REPO_ROOT / "data" / "index"
    SEPARATOR: ClassVar[str] = "\n\n"
    FILE: ClassVar[str] = "chunks.jsonl"
    USAGE: ClassVar[str] = (
        "usage: uv run --locked python -m ragdemo.index.chunk VERSION"
    )

    chunk_id: str
    url: str
    text: str

    def to_json(self) -> dict[str, Any]:
        return asdict(self)


def page_text(texts: Sequence[str]) -> str:
    """The section texts of a page, in order, as plain text. Empty texts are not used."""
    return Chunk.SEPARATOR.join(text for text in texts if text)


def split_text(
    text: str, encoding: tiktoken.Encoding, size: int, overlap: int
) -> list[str]:
    """`text` in windows of `size` tokens; each window starts `size - overlap` tokens
    after the one before it.

    Each chunk is an exact part of `text`, cut at the start of a character, so no
    character is broken.
    """
    tokens = encoding.encode(text)
    _, offsets = encoding.decode_with_offsets(tokens)
    chunks = []
    start = 0
    while True:
        end = start + size
        if end >= len(tokens):
            chunks.append(text[offsets[start] :])
            return chunks
        chunks.append(text[offsets[start] : offsets[end]])
        start = end - overlap


def chunk_page(
    url: str, texts: Sequence[str], encoding: tiktoken.Encoding, size: int, overlap: int
) -> list[Chunk]:
    """The baseline chunks of one page. The id of a chunk is `<url>#chunk-NNN`, from
    000 in page order."""
    text = page_text(texts)
    if not text:
        raise ChunkError(f"chunk: {url}: the page has no text")
    return [
        Chunk(f"{url}#chunk-{number:03d}", url, part)
        for number, part in enumerate(split_text(text, encoding, size, overlap))
    ]


def tokenizer(model: str) -> tiktoken.Encoding:
    """The tiktoken encoding of the embedding model `model`."""
    try:
        return tiktoken.encoding_for_model(model)
    except KeyError as cause:
        raise ChunkError(
            f"chunk: no tokenizer for the embedding model {model!r}"
        ) from cause


def run(
    version: str, *, root: Path = REPO_ROOT, index_dir: Path = Chunk.FOLDER
) -> Path:
    """Write the chunks of each page of `corpus-v1` to
    `<index_dir>/<version>/chunks.jsonl`, in manifest order. Return the path."""
    config = load_config(version, root / "config")
    corpus = load_corpus(root)
    pages: dict[str, list[str]] = {}
    for section in corpus.sections.values():
        pages.setdefault(section.page_url, []).append(section.text)

    encoding = tokenizer(config.embedding_model)
    chunks = [
        part
        for url, texts in pages.items()
        for part in chunk_page(
            url,
            texts,
            encoding,
            config.chunk_size_tokens,
            config.chunk_overlap_tokens,
        )
    ]

    path = index_dir / version / Chunk.FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = "".join(
        json.dumps(part.to_json(), ensure_ascii=False) + "\n" for part in chunks
    )
    write_atomic(path, lines.encode("utf-8"))
    logging.getLogger(__name__).info(
        "chunk: %s: %d pages, %d chunks, encoding %s, written to %s",
        version,
        len(pages),
        len(chunks),
        encoding.name,
        path,
    )
    return path


def main(arguments: list[str], **run_options: Any) -> int:
    if len(arguments) != 1:
        print(Chunk.USAGE, file=sys.stderr)
        return USAGE_EXIT_CODE
    return run_command(
        [],
        Chunk.USAGE,
        lambda: run(arguments[0], **run_options),
        (ChunkError, SettingsError, QuestionsError),
        logging.getLogger(__name__),
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
