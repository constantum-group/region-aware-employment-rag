"""Baseline answer: the retrieved chunks and the question in one prompt, one call.

No citation instruction and no refusal instruction (honest baseline, R-16).
The contract is in ARCHITECTURE.md §2.15. The prompt is `prompts/baseline.txt`.
"""

from __future__ import annotations

import time
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any, ClassVar, NamedTuple

from anthropic import Anthropic

from ragdemo.costs import Call, CallLog
from ragdemo.files import REPO_ROOT
from ragdemo.settings import PipelineConfig, Settings


class GenerateError(Exception):
    """The answer model did not give a complete answer, or the prompt file is
    wrong. The text gives the module and the cause."""


class Generated(NamedTuple):
    """The answer text, the API call that made it, and the source numbers of the
    citation markers in the order of their first use (none for the baseline)."""

    text: str
    calls: list[Call]
    markers: tuple[int, ...] = ()


class Prompt(NamedTuple):
    """A prompt file: the first paragraph is the system prompt; the rest is the
    template of the user message, with `{context}` and `{question}`."""

    system: str
    template: str

    @classmethod
    def read(cls, path: Path) -> Prompt:
        system, separator, template = path.read_text(encoding="utf-8").partition("\n\n")
        if not separator or "{context}" not in template or "{question}" not in template:
            raise GenerateError(
                f"generate: {path.name} must have a system paragraph, an empty "
                "line, then a template with {context} and {question}"
            )
        return cls(system.strip(), template.strip())

    def message(self, question: str, chunks: Sequence[str]) -> str:
        return self.template.format(
            context="\n\n---\n\n".join(chunks), question=question
        )


class BaselineGenerator:
    """Answers a question from the given chunks with the answer model."""

    PROMPT: ClassVar[Path] = REPO_ROOT / "prompts" / "baseline.txt"

    def __init__(self, client: Any, config: PipelineConfig, call_log: CallLog) -> None:
        self.client = client
        self.config = config
        self.call_log = call_log
        self.prompt = Prompt.read(self.PROMPT)

    @classmethod
    def connect(cls, settings: Settings, call_log: CallLog) -> BaselineGenerator:
        """A generator with the Anthropic client of `settings`: no retry, a named
        timeout (RULES.md §7)."""
        client = Anthropic(
            api_key=settings.anthropic_api_key,
            max_retries=settings.config.api_max_retries,
            timeout=settings.config.api_timeout_seconds,
        )
        return cls(client, settings.config, call_log)

    def generate(self, question: str, chunks: Sequence[str]) -> Generated:
        """The answer to `question` from `chunks`. One API call, one call log line.
        An answer that is not complete raises `GenerateError` (D-new-setup-10)."""
        response, call = self.request(
            question, chunks, {"effort": self.config.answer_effort}
        )
        text = self.text_of(response)
        if not text:
            raise GenerateError("generate: the answer has no text")
        return Generated(text, [call])

    def stream(self, question: str, chunks: Sequence[str]) -> Iterator[str | Generated]:
        """The answer of `generate`, streamed for the app (ARCHITECTURE.md §2.37):
        each piece of the answer text as it comes, then the `Generated` of the
        full answer. The same request as `generate`, with `stream=True`."""
        for item in self.stream_request(
            question, chunks, {"effort": self.config.answer_effort}
        ):
            if isinstance(item, str):
                yield item
                continue
            text, call = item
            if not text:
                raise GenerateError("generate: the answer has no text")
            yield Generated(text, [call])

    def arguments(
        self, question: str, chunks: Sequence[str], output: dict[str, Any]
    ) -> dict[str, Any]:
        """The arguments of `messages.create` for one answer: the prompt of this
        generator, `output` as `output_config`, and `thinking` only when the config
        sets `answer_thinking` (ARCHITECTURE.md §2.38)."""
        arguments: dict[str, Any] = {
            "model": self.config.answer_model,
            "max_tokens": self.config.answer_max_tokens,
            "system": self.prompt.system,
            "messages": [
                {"role": "user", "content": self.prompt.message(question, chunks)}
            ],
            "output_config": output,
        }
        if self.config.answer_thinking is not None:
            arguments["thinking"] = {"type": self.config.answer_thinking}
        return arguments

    def request(
        self, question: str, chunks: Sequence[str], output: dict[str, Any]
    ) -> tuple[Any, Call]:
        """One request with the prompt of this generator and `output` as
        `output_config`, logged in the call log. A stop that is not `end_turn`
        raises `GenerateError` after the log line."""
        start = time.perf_counter()
        response = self.client.messages.create(
            **self.arguments(question, chunks, output)
        )
        usage = response.usage
        call = self.finish_call(
            start, usage.input_tokens, usage.output_tokens, response.stop_reason
        )
        return response, call

    def stream_request(
        self, question: str, chunks: Sequence[str], output: dict[str, Any]
    ) -> Iterator[str | tuple[str, Call]]:
        """The request of `request`, streamed: each piece of the reply text (a
        thinking piece is not used), then the full reply text, with the white space
        at the start and the end removed, and its call log line. A stop that is not
        `end_turn` raises `GenerateError` after the log line. An error in the
        middle of the stream adds no log line (the SDK gives no token count)."""
        start = time.perf_counter()
        parts: list[str] = []
        input_tokens = output_tokens = 0
        stop_reason = None
        with self.client.messages.create(
            **self.arguments(question, chunks, output), stream=True
        ) as events:
            for event in events:
                if event.type == "message_start":
                    input_tokens = event.message.usage.input_tokens
                elif (
                    event.type == "content_block_delta"
                    and event.delta.type == "text_delta"
                ):
                    parts.append(event.delta.text)
                    yield event.delta.text
                elif event.type == "message_delta":
                    stop_reason = event.delta.stop_reason
                    output_tokens = event.usage.output_tokens
        call = self.finish_call(start, input_tokens, output_tokens, stop_reason)
        yield "".join(parts).strip(), call

    def finish_call(
        self, start: float, input_tokens: int, output_tokens: int, stop_reason: Any
    ) -> Call:
        """The call log line of one answer call that started at `start`. A stop
        that is not `end_turn` raises `GenerateError` after the line."""
        model = self.config.answer_model
        latency = round((time.perf_counter() - start) * 1000)
        call = self.call_log.record(
            "answer", model, input_tokens, output_tokens, latency
        )
        if stop_reason != "end_turn":
            raise GenerateError(
                f"generate: the answer stopped with {stop_reason!r}, "
                f"not 'end_turn' (answer_max_tokens={self.config.answer_max_tokens})"
            )
        return call

    @staticmethod
    def text_of(response: Any) -> str:
        """The text blocks of a response, joined, with the white space at the start
        and the end removed; a thinking block is not used."""
        return "".join(
            block.text for block in response.content if block.type == "text"
        ).strip()
