"""Grounded answer for fix4: numbered sources, a citation `[n]` for each claim, the
exact refusal sentence, and a JSON reply (structured output).

The contract is in ARCHITECTURE.md §2.34.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any, ClassVar

from ragdemo.contract import REFUSAL_TEXT
from ragdemo.files import REPO_ROOT
from ragdemo.generate.baseline import BaselineGenerator, Generated, GenerateError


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
        numbered = [f"[{number}] {text}" for number, text in enumerate(chunks, 1)]
        response, call = self.request(
            question,
            numbered,
            {
                "effort": self.config.answer_effort,
                "format": {"type": "json_schema", "schema": self.SCHEMA},
            },
        )
        answer, refused = self.reply(self.text_of(response))
        markers = self.markers(answer)
        if refused != (answer == REFUSAL_TEXT):
            raise GenerateError(
                f"generate: 'refused' is {refused}, but the answer is "
                f"{'' if answer == REFUSAL_TEXT else 'not '}the refusal text"
            )
        wrong = [number for number in markers if not 1 <= number <= len(chunks)]
        if wrong:
            raise GenerateError(
                f"generate: the answer cites source {wrong[0]}, but there are "
                f"{len(chunks)} sources"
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
