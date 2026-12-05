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
from ragdemo.eval.questions import CorpusSection, QuestionsError, load_corpus
from ragdemo.files import REPO_ROOT, write_atomic
from ragdemo.settings import SettingsError, load_config


class ChunkError(Exception):
    """A page has no text. The text gives the module and the page."""


@dataclass(frozen=True)
class Chunk:
    """One chunk (ARCHITECTURE.md §3). A baseline chunk has no title, no section and
    no region; a section chunk (fix1, §2.30) has all three."""

    FOLDER: ClassVar[Path] = REPO_ROOT / "data" / "index"
    SEPARATOR: ClassVar[str] = "\n\n"
    PATH_SEPARATOR: ClassVar[str] = " › "
    FILE: ClassVar[str] = "chunks.jsonl"
    USAGE: ClassVar[str] = (
        "usage: uv run --locked python -m ragdemo.index.chunk VERSION"
    )

    chunk_id: str
    url: str
    text: str
    title: str | None = None
    section: str | None = None
    region: str | None = None

    def to_json(self) -> dict[str, Any]:
        """The JSON line. A baseline chunk keeps its 3 keys, so its file does not
        change."""
        return {key: value for key, value in asdict(self).items() if value is not None}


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


def heading_paths(page_url: str, sections: Sequence[CorpusSection]) -> list[list[str]]:
    """The heading path of each section of one page: the page title, the h2 heading,
    the h3 heading. A level 1 section has only the title."""
    paths = []
    parent: str | None = None
    for section in sections:
        if section.title is None or section.heading is None or section.level is None:
            raise ChunkError(f"chunk: {page_url}: a section has no title or heading")
        if section.level == 1:
            paths.append([section.title])
            continue
        if section.level == 2:
            parent = section.heading
            paths.append([section.title, section.heading])
            continue
        paths.append([section.title, *([parent] if parent else []), section.heading])
    return paths


@dataclass(frozen=True)
class SectionChunker:
    """The fix1 chunker (ARCHITECTURE.md §2.30): one chunk for each section, a
    section below `minimum` tokens joins the next one, and a section above `size`
    tokens is cut at paragraph borders, then at line borders."""

    encoding: tiktoken.Encoding
    size: int
    minimum: int

    def chunk(
        self, page_url: str, sections: Sequence[tuple[str, CorpusSection]]
    ) -> list[Chunk]:
        """The chunks of one page. Each text starts with the header
        `[<region>] <title> › <h2> › <h3>` of the section that its part starts
        with."""
        paths = heading_paths(page_url, [section for _, section in sections])
        known = [
            (key, section, path)
            for (key, section), path in zip(sections, paths, strict=True)
            if section.text
        ]
        if not known:
            raise ChunkError(f"chunk: {page_url}: the page has no text")

        chunks: list[Chunk] = []
        for group in self.groups(known):
            pieces = [
                (index, piece)
                for index, (_, section, _) in enumerate(group)
                for piece in self.split(
                    section.text if index == 0 else f"{section.heading}\n{section.text}"
                )
            ]
            for index, part in self.pack(pieces, Chunk.SEPARATOR):
                key, section, path = group[index]
                if section.url is None:
                    raise ChunkError(f"chunk: {page_url}: {key} has no section URL")
                chunks.append(
                    Chunk(
                        f"{page_url}#chunk-{len(chunks):03d}",
                        section.url,
                        f"[{section.region}] {Chunk.PATH_SEPARATOR.join(path)}"
                        + Chunk.SEPARATOR
                        + part,
                        section.title,
                        key,
                        section.region,
                    )
                )
        return chunks

    def groups(
        self, items: list[tuple[str, CorpusSection, list[str]]]
    ) -> list[list[tuple[str, CorpusSection, list[str]]]]:
        """The sections in groups: a section below `minimum` tokens joins the next
        one; a small last section joins the group before it."""
        groups: list[list[tuple[str, CorpusSection, list[str]]]] = []
        pending: list[tuple[str, CorpusSection, list[str]]] = []
        for item in items:
            pending.append(item)
            if self.tokens(item[1].text) >= self.minimum:
                groups.append(pending)
                pending = []
        if pending and groups:
            groups[-1].extend(pending)
        elif pending:
            groups.append(pending)
        return groups

    def split(
        self, text: str, separators: tuple[str, ...] = (Chunk.SEPARATOR, "\n")
    ) -> list[str]:
        """`text` in parts of at most `size` tokens, cut at paragraph borders. A
        paragraph longer than `size` is cut at line borders, and a line longer than
        `size` in token windows with no overlap."""
        separator, *rest = separators
        pieces: list[str] = []
        for paragraph in text.split(separator):
            if not paragraph:
                continue
            if self.tokens(paragraph) <= self.size:
                pieces.append(paragraph)
                continue
            pieces.extend(
                self.split(paragraph, tuple(rest))
                if rest
                else split_text(paragraph, self.encoding, self.size, 0)
            )
        return [
            part for _, part in self.pack([(0, piece) for piece in pieces], separator)
        ]

    def pack(
        self, pieces: list[tuple[int, str]], separator: str
    ) -> list[tuple[int, str]]:
        """The pieces joined with `separator` into parts of at most `size` tokens, in
        order. Each part keeps the number of its first piece."""
        parts: list[tuple[int, str]] = []
        number, current = 0, ""
        for index, piece in pieces:
            if not current:
                number, current = index, piece
                continue
            joined = current + separator + piece
            if self.tokens(joined) > self.size:
                parts.append((number, current))
                number, current = index, piece
                continue
            current = joined
        if current:
            parts.append((number, current))
        return parts

    def tokens(self, text: str) -> int:
        return len(self.encoding.encode(text))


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
    pages: dict[str, list[tuple[str, CorpusSection]]] = {}
    for key, section in corpus.sections.items():
        pages.setdefault(section.page_url, []).append((key, section))

    encoding = tokenizer(config.embedding_model)
    if config.chunker == "fixed":
        chunks = [
            part
            for url, sections in pages.items()
            for part in chunk_page(
                url,
                [section.text for _, section in sections],
                encoding,
                config.chunk_size_tokens,
                config.chunk_overlap_tokens,
            )
        ]
    else:
        if config.chunk_min_tokens is None:
            raise ChunkError("chunk: the chunker 'sections' needs chunk_min_tokens")
        chunker = SectionChunker(
            encoding, config.chunk_size_tokens, config.chunk_min_tokens
        )
        chunks = [
            part
            for url, sections in pages.items()
            for part in chunker.chunk(url, sections)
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
