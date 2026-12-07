"""Grounded answer for fix4: numbered sources, a citation `[n]` for each claim, the
exact refusal sentence, and a JSON reply (structured output).

The contract is in ARCHITECTURE.md §2.34.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any, ClassVar

from ragdemo.contract import REFUSAL_TEXT
from ragdemo.costs import Call
from ragdemo.files import REPO_ROOT
from ragdemo.generate.baseline import BaselineGenerator, Generated, GenerateError


class AnswerText:
    """The text of the JSON key `answer` of a reply that comes in pieces
    (ARCHITECTURE.md §2.37). `feed` gives the new text after each piece. It does
    not check the reply: `GroundedGenerator.reply` checks the full reply."""

    # The start of the value: the key, the colon and the opening quote.
    KEY: ClassVar[re.Pattern[str]] = re.compile(r'"answer"\s*:\s*"')
    # The closing quote: a quote after an even number of backslashes.
    END: ClassVar[re.Pattern[str]] = re.compile(r'(?<!\\)((?:\\\\)*)"')
    # An escape at the end that is not complete yet: `\` or `\u` with 0 to 3 digits.
    OPEN: ClassVar[re.Pattern[str]] = re.compile(r"(\\+)(u[0-9a-fA-F]{0,3})?$")

    def __init__(self) -> None:
        self.reply = ""
        self.sent = ""

    def feed(self, piece: str) -> str:
        """Add `piece` to the reply; return the text of `answer` that is new."""
        self.reply += piece
        key = self.KEY.search(self.reply)
        if key is None:
            return ""
        raw = self.reply[key.end() :]
        end = self.END.search(raw)
        if end is not None:
            raw = raw[: end.start() + len(end.group(1))]
        else:
            escape = self.OPEN.search(raw)
            if escape is not None and len(escape.group(1)) % 2 == 1:
                raw = raw[: escape.end(1) - 1]
        try:
            text = json.loads(f'"{raw}"', strict=False)
        except ValueError as cause:
            raise GenerateError(
                f"generate: the streamed reply has a wrong escape ({cause})"
            ) from cause
        if text and "\ud800" <= text[-1] <= "\udbff":
            text = text[:-1]  # the second half of a surrogate pair comes later
        new = text[len(self.sent) :]
        self.sent = text
        return new


class GroundedGenerator(BaselineGenerator):
    """Answers only from the numbered chunks. A reply that is not the JSON of
    `SCHEMA`, a citation of a source that does not exist, or a `refused` value
    that does not agree with the text raises `GenerateError` (D-new-fix4-01)."""

    PROMPT: ClassVar[Path] = REPO_ROOT / "prompts" / "fixed.txt"
    SCHEMA: ClassVar[dict[str, Any]] = {
        "type": "object",
        "properties": {"answer": {"type": "string"}, "refused": {"type": "boolean"}},
        "required": ["answer", "refused"],
        "additionalProperties": False,
    }
    MARKER: ClassVar[re.Pattern[str]] = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")

    def generate(self, question: str, chunks: Sequence[str]) -> Generated:
        """The answer to `question` from `chunks`, numbered from 1, and the source
        numbers of its citations. One API call, one call log line."""
        response, call = self.request(question, self.numbered(chunks), self.output())
        return self.finish(self.text_of(response), call, len(chunks))

    def stream(self, question: str, chunks: Sequence[str]) -> Iterator[str | Generated]:
        """The answer of `generate`, streamed for the app (ARCHITECTURE.md §2.37):
        each new piece of the text of the JSON key `answer` as the reply comes,
        then the `Generated` of the full reply, with the checks of `generate`."""
        decoder = AnswerText()
        for item in self.stream_request(question, self.numbered(chunks), self.output()):
            if isinstance(item, str):
                piece = decoder.feed(item)
                if piece:
                    yield piece
                continue
            text, call = item
            yield self.finish(text, call, len(chunks))

    def output(self) -> dict[str, Any]:
        """The `output_config` of the request: the effort and the JSON schema."""
        return {
            "effort": self.config.answer_effort,
            "format": {"type": "json_schema", "schema": self.SCHEMA},
        }

    @staticmethod
    def numbered(chunks: Sequence[str]) -> list[str]:
        """The chunks as the numbered sources `[1] <text>` … `[n] <text>`."""
        return [f"[{number}] {text}" for number, text in enumerate(chunks, 1)]

    def finish(self, text: str, call: Call, count: int) -> Generated:
        """The checked answer of the reply `text` for `count` sources."""
        answer, refused = self.reply(text)
        markers = self.markers(answer)
        if refused != (answer == REFUSAL_TEXT):
            raise GenerateError(
                f"generate: 'refused' is {refused}, but the answer is "
                f"{'' if answer == REFUSAL_TEXT else 'not '}the refusal text"
            )
        wrong = [number for number in markers if not 1 <= number <= count]
        if wrong:
            raise GenerateError(
                f"generate: the answer cites source {wrong[0]}, but there are "
                f"{count} sources"
            )
        return Generated(answer, [call], markers)

    @staticmethod
    def reply(text: str) -> tuple[str, bool]:
        """The answer and the `refused` value of the JSON reply."""
        try:
            data = json.loads(text)
            answer, refused = data["answer"], data["refused"]
        except (json.JSONDecodeError, KeyError, TypeError) as cause:
            raise GenerateError(
                f"generate: the reply is not the JSON answer ({type(cause).__name__})"
            ) from cause
        if type(answer) is not str or type(refused) is not bool:
            raise GenerateError(
                "generate: the reply needs a text 'answer' and a true or false "
                "'refused'"
            )
        if not answer.strip():
            raise GenerateError("generate: the answer has no text")
        return answer.strip(), refused

    @classmethod
    def markers(cls, answer: str) -> tuple[int, ...]:
        """The source numbers of the markers `[n]` and `[n, m]`, in the order of
        their first use, each one time."""
        numbers = (
            int(number)
            for group in cls.MARKER.findall(answer)
            for number in group.split(",")
        )
        return tuple(dict.fromkeys(numbers))


class GroundedV2Generator(GroundedGenerator):
    """The grounded answer of fix5 (D-new-fixedv1-01): the rules and the reply of
    `GroundedGenerator`, plus two prompt rules against the unsupported citations of
    fix4 (eval/ablation.md §6): one fact in each sentence (cause B), and the
    conditions and exceptions of a rule as the source gives them (cause C)."""

    PROMPT: ClassVar[Path] = REPO_ROOT / "prompts" / "grounded-v2.txt"


class GroundedV3Generator(GroundedGenerator):
    """The grounded answer of fix7 (D-new-fixedv1-12): the prompt of
    `GroundedV2Generator` plus one rule against the partial answers of the
    35-question dev runs (eval/ablation.md §2.8): each option, first step, time
    limit and document that the sources give for the question."""

    PROMPT: ClassVar[Path] = REPO_ROOT / "prompts" / "grounded-v3.txt"


class GroundedV4Generator(GroundedGenerator):
    """The grounded answer of fix9 (D-new-fixedv2-07 item B, ARCHITECTURE.md
    §2.38): the prompt of `GroundedV3Generator` with no `refused` rule, and a
    reply `{"answer": <text>}` with no `refused` field. A refusal is the exact
    refusal sentence, so a model with no thinking cannot give a `refused` value
    that does not agree with the text (the stop of fix6)."""

    PROMPT: ClassVar[Path] = REPO_ROOT / "prompts" / "grounded-v4.txt"
    SCHEMA: ClassVar[dict[str, Any]] = {
        "type": "object",
        "properties": {"answer": {"type": "string"}},
        "required": ["answer"],
        "additionalProperties": False,
    }

    @staticmethod
    def reply(text: str) -> tuple[str, bool]:
        """The answer of the JSON reply, and true when it is the refusal text."""
        try:
            data = json.loads(text)
            answer = data["answer"]
        except (json.JSONDecodeError, KeyError, TypeError) as cause:
            raise GenerateError(
                f"generate: the reply is not the JSON answer ({type(cause).__name__})"
            ) from cause
        if type(answer) is not str or set(data) != {"answer"}:
            raise GenerateError(
                "generate: the reply needs exactly one key, a text 'answer'"
            )
        if not answer.strip():
            raise GenerateError("generate: the answer has no text")
        return answer.strip(), answer.strip() == REFUSAL_TEXT
