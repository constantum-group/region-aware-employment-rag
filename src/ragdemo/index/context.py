"""Search lines for fix10 ("contextual chunks"): for each chunk, a model writes one
line of plain questions that the chunk answers. The line is used only in the search
texts (the vector search, the keyword search, or both); the answer model and the
sources keep the original chunk text.

Usage: uv run --locked python -m ragdemo.index.context VERSION

The contract is in ARCHITECTURE.md §2.40 (D-new-fixedv2-10).
"""

from __future__ import annotations

import json
import logging
import re
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar, Literal

from anthropic import Anthropic
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ragdemo.command import USAGE_EXIT_CODE, run_command
from ragdemo.costs import Call, CallLog, CostsError, Prices
from ragdemo.files import REPO_ROOT, problems, sha256, write_atomic
from ragdemo.index.chunk import Chunk
from ragdemo.settings import ContextUse, PipelineConfig, Settings, SettingsError, load

Target = Literal["vector", "keyword"]


class ContextError(Exception):
    """A search line is missing or wrong, the prompt file is wrong, or the model did
    not give a complete line. The text gives the module and the cause."""


@dataclass(frozen=True)
class ContextPrompt:
    """`prompts/context.txt`: the first paragraph is the system prompt; the rest is
    the template of the user message, with `{page}` and `{chunk}`. `sha256` is the
    hash of the file bytes: a line written with another prompt is not used."""

    PATH: ClassVar[Path] = REPO_ROOT / "prompts" / "context.txt"

    system: str
    template: str
    sha256: str

    @classmethod
    def read(cls, path: Path = PATH) -> ContextPrompt:
        data = path.read_bytes()
        system, separator, template = data.decode("utf-8").partition("\n\n")
        if (
            not system.strip()
            or not separator
            or "{page}" not in template
            or "{chunk}" not in template
        ):
            raise ContextError(
                f"context: {path.name} must have a system paragraph, an empty line, "
                "then a template with {page} and {chunk}"
            )
        return cls(system.strip(), template.strip(), sha256(data))

    def message(self, page: str, chunk: str) -> str:
        """The template with the page and the chunk, in one pass, so that a page
        text with `{chunk}` or with braces does not change the result."""
        values = {"{page}": page, "{chunk}": chunk}
        return re.sub(r"\{page\}|\{chunk\}", lambda m: values[m[0]], self.template)


class LineRecord(BaseModel):
    """One line of `data/context/<model>.jsonl`."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    chunk_sha256: str = Field(min_length=64, max_length=64)
    prompt_sha256: str = Field(min_length=64, max_length=64)
    line: str = Field(min_length=1)


class ContextLines:
    """The search lines of one model, keyed by the sha256 of the chunk text and of
    the prompt. The file is committed, so a fresh clone gets the measured lines
    with no API call (D-new-fixedv2-10)."""

    FOLDER: ClassVar[Path] = REPO_ROOT / "data" / "context"

    def __init__(self, path: Path, prompt_sha256: str, records: list[LineRecord]):
        self.path = path
        self.prompt_sha256 = prompt_sha256
        self.records = {(r.chunk_sha256, r.prompt_sha256): r for r in records}

    @classmethod
    def load(
        cls, model: str, prompt_sha256: str, folder: Path | None = None
    ) -> ContextLines:
        """The lines of `model`. No file: no lines. A line that is not a correct
        record raises `ContextError` with its line number."""
        path = (folder or cls.FOLDER) / f"{model}.jsonl"
        records = []
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            for number, line in enumerate(text.splitlines(), start=1):
                try:
                    records.append(LineRecord.model_validate_json(line))
                except ValidationError as cause:
                    raise ContextError(
                        f"context: {path.name} line {number}: {problems(cause)}"
                    ) from cause
        return cls(path, prompt_sha256, records)

    @staticmethod
    def key(part: Chunk) -> str:
        return sha256(part.text.encode("utf-8"))

    def has(self, part: Chunk) -> bool:
        return (self.key(part), self.prompt_sha256) in self.records

    def line_of(self, part: Chunk) -> str:
        record = self.records.get((self.key(part), self.prompt_sha256))
        if record is None:
            raise ContextError(
                f"context: {self.path.name} has no search line for {part.chunk_id} "
                "with prompts/context.txt: run make context with the version of "
                "this config"
            )
        return record.line

    def add(self, part: Chunk, line: str) -> None:
        record = LineRecord(
            chunk_sha256=self.key(part), prompt_sha256=self.prompt_sha256, line=line
        )
        self.records[(record.chunk_sha256, record.prompt_sha256)] = record

    def save(self) -> None:
        """Write each record, in the order of their first addition."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        text = "".join(
            json.dumps(record.model_dump(), ensure_ascii=False) + "\n"
            for record in self.records.values()
        )
        write_atomic(self.path, text.encode("utf-8"))


@dataclass(frozen=True)
class SearchLines:
    """The search lines of a version and where they are used (`context_use`)."""

    lines: ContextLines
    use: ContextUse

    SEPARATOR: ClassVar[str] = Chunk.SEPARATOR

    @classmethod
    def of(
        cls, config: PipelineConfig, folder: Path | None = None
    ) -> SearchLines | None:
        """The search lines of `config`; None when it has no `context_model`."""
        if config.context_model is None or config.context_use is None:
            return None
        prompt = ContextPrompt.read()
        return cls(
            ContextLines.load(config.context_model, prompt.sha256, folder),
            config.context_use,
        )

    def texts(self, chunks: Sequence[Chunk], target: Target) -> list[str] | None:
        """The search text of each chunk for `target`: the chunk text, an empty line
        and its search line. None when `target` does not use the lines (the search
        uses the chunk texts)."""
        if self.use not in (target, "both"):
            return None
        return [
            part.text + self.SEPARATOR + self.lines.line_of(part) for part in chunks
        ]


def page_of(part: Chunk) -> str:
    """The page URL of a chunk: its id without `#chunk-NNN` (§2.11, §2.30)."""
    page, separator, _ = part.chunk_id.rpartition("#chunk-")
    if not separator:
        raise ContextError(
            f"context: {part.chunk_id} is not a chunk id <page>#chunk-NNN"
        )
    return page


def page_texts(chunks: Sequence[Chunk]) -> dict[str, str]:
    """The text of each page: the texts of its chunks, in order, with an empty line
    between two chunks."""
    pages: dict[str, list[str]] = {}
    for part in chunks:
        pages.setdefault(page_of(part), []).append(part.text)
    return {page: Chunk.SEPARATOR.join(texts) for page, texts in pages.items()}


class ContextWriter:
    """Writes the search line of one chunk with `context_model`: one call, no
    thinking (`thinking: disabled`, Claude Haiku 5.5), at most
    `context_max_tokens` output tokens."""

    def __init__(
        self,
        client: Any,
        config: PipelineConfig,
        call_log: CallLog,
        prompt: ContextPrompt,
    ) -> None:
        if config.context_model is None or config.context_max_tokens is None:
            raise ContextError("context: the config has no context_model")
        self.client = client
        self.model = config.context_model
        self.max_tokens = config.context_max_tokens
        self.call_log = call_log
        self.prompt = prompt

    @classmethod
    def connect(cls, settings: Settings, call_log: CallLog) -> ContextWriter:
        """A writer with the Anthropic client of `settings`: no retry, a named
        timeout (RULES.md §7)."""
        client = Anthropic(
            api_key=settings.anthropic_api_key,
            max_retries=settings.config.api_max_retries,
            timeout=settings.config.api_timeout_seconds,
        )
        return cls(client, settings.config, call_log, ContextPrompt.read())

    def write(self, page: str, chunk: str) -> tuple[str, Call]:
        """The search line of `chunk` of `page`: the reply text, with each run of
        white space (also a line break) made one space. A stop that is not
        `end_turn` or an empty reply raises `ContextError` after the call log line."""
        start = time.perf_counter()
        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=self.prompt.system,
            messages=[{"role": "user", "content": self.prompt.message(page, chunk)}],
            thinking={"type": "disabled"},
        )
        latency = round((time.perf_counter() - start) * 1000)
        usage = response.usage
        call = self.call_log.record(
            "context", self.model, usage.input_tokens, usage.output_tokens, latency
        )
        if response.stop_reason != "end_turn":
            raise ContextError(
                f"context: the line stopped with {response.stop_reason!r}, not "
                f"'end_turn' (context_max_tokens={self.max_tokens})"
            )
        text = "".join(b.text for b in response.content if b.type == "text")
        line = " ".join(text.split())
        if not line:
            raise ContextError("context: the reply has no text")
        return line, call


def read_chunks(folder: Path) -> list[Chunk]:
    path = folder / Chunk.FILE
    if not path.is_file():
        raise ContextError(
            f"context: {path} not found: run make chunk VERSION={folder.name}"
        )
    chunks = []
    text = path.read_text(encoding="utf-8")
    for number, line in enumerate(text.splitlines(), start=1):
        try:
            chunks.append(Chunk(**json.loads(line)))
        except (json.JSONDecodeError, TypeError) as cause:
            raise ContextError(f"context: {path} line {number}: {cause}") from cause
    return chunks


PROGRESS_EVERY = 50  # an INFO line every 50 new lines (log only)


def run(
    version: str,
    *,
    index_dir: Path = Chunk.FOLDER,
    lines_dir: Path | None = None,
    writer: ContextWriter | None = None,
) -> Path:
    """Write the missing search line of each chunk of `version` to
    `data/context/<context_model>.jsonl`. A chunk that has a line costs no call.
    Return the path of the file."""
    settings = load(version)
    config = settings.config
    if config.context_model is None:
        raise ContextError(f"context: the version {version} has no context_model")
    if writer is None:
        writer = ContextWriter.connect(settings, CallLog(Prices.load()))
    chunks = read_chunks(index_dir / version)
    lines = ContextLines.load(config.context_model, writer.prompt.sha256, lines_dir)
    pages = page_texts(chunks)
    missing = [part for part in chunks if not lines.has(part)]
    logger = logging.getLogger(__name__)
    calls: list[Call] = []
    for number, part in enumerate(missing, start=1):
        line, call = writer.write(pages[page_of(part)], part.text)
        lines.add(part, line)
        lines.save()  # after each paid line: a stopped run keeps each line it paid for
        calls.append(call)
        if number % PROGRESS_EVERY == 0:
            logger.info(
                "context: %s: %d of %d new lines", version, number, len(missing)
            )
    lines.save()
    logger.info(
        "context: %s: %d chunks, %d had a line, %d API calls, %d input and %d output "
        "tokens, USD %.6f, written to %s",
        version,
        len(chunks),
        len(chunks) - len(missing),
        len(calls),
        sum(call.input_tokens for call in calls),
        sum(call.output_tokens for call in calls),
        sum(call.cost_usd for call in calls),
        lines.path,
    )
    return lines.path


def main(arguments: list[str], **run_options: Any) -> int:
    usage = "usage: uv run --locked python -m ragdemo.index.context VERSION"
    if len(arguments) != 1:
        print(usage, file=sys.stderr)
        return USAGE_EXIT_CODE
    return run_command(
        [],
        usage,
        lambda: run(arguments[0], **run_options),
        (ContextError, SettingsError, CostsError),
        logging.getLogger(__name__),
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
