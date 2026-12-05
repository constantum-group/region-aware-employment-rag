"""Baseline answer: the retrieved chunks and the question in one prompt, one call.

No citation instruction and no refusal instruction (honest baseline, R-16).
The contract is in ARCHITECTURE.md §2.15. The prompt is `prompts/baseline.txt`.
"""

from __future__ import annotations

import time
from collections.abc import Sequence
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

    def request(
        self, question: str, chunks: Sequence[str], output: dict[str, Any]
    ) -> tuple[Any, Call]:
        """One request with the prompt of this generator and `output` as
        `output_config`, logged in the call log. A stop that is not `end_turn`
        raises `GenerateError` after the log line."""
        model = self.config.answer_model
        start = time.perf_counter()
        response = self.client.messages.create(
            model=model,
            max_tokens=self.config.answer_max_tokens,
            system=self.prompt.system,
            messages=[
                {"role": "user", "content": self.prompt.message(question, chunks)}
            ],
            output_config=output,
        )
        latency = round((time.perf_counter() - start) * 1000)
        usage = response.usage
        call = self.call_log.record(
            "answer", model, usage.input_tokens, usage.output_tokens, latency
        )
        if response.stop_reason != "end_turn":
            raise GenerateError(
                f"generate: the answer stopped with {response.stop_reason!r}, "
                f"not 'end_turn' (answer_max_tokens={self.config.answer_max_tokens})"
            )
        return response, call

    @staticmethod
    def text_of(response: Any) -> str:
        """The text blocks of a response, joined, with the white space at the start
        and the end removed; a thinking block is not used."""
        return "".join(
            block.text for block in response.content if block.type == "text"
        ).strip()
