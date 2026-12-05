"""Rerank for fix3b: one call to the rerank model orders the fused candidates, and
the best `top_k` are kept (D-new-libraries-03).

The contract is in ARCHITECTURE.md §2.33.
"""

from __future__ import annotations

import json
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any, ClassVar

from ragdemo.costs import Call, CallLog
from ragdemo.files import REPO_ROOT
from ragdemo.generate.baseline import Prompt
from ragdemo.index.embed import Hit
from ragdemo.settings import PipelineConfig


class RerankError(Exception):
    """The rerank model did not give a complete ranking. The text gives the module
    and the cause."""


class Reranker:
    """Orders the candidate chunks of a question with the rerank model."""

    PROMPT: ClassVar[Path] = REPO_ROOT / "prompts" / "rerank.txt"
    SCHEMA: ClassVar[dict[str, Any]] = {
        "type": "object",
        "properties": {"ranking": {"type": "array", "items": {"type": "integer"}}},
        "required": ["ranking"],
        "additionalProperties": False,
    }

    def __init__(self, client: Any, config: PipelineConfig, call_log: CallLog) -> None:
        if config.rerank_model is None:
            raise RerankError("rerank: the config has no rerank_model")
        self.client = client
        self.config = config
        self.model = config.rerank_model
        self.call_log = call_log
        self.prompt = Prompt.read(self.PROMPT)

    def rerank(
        self, question: str, hits: Sequence[Hit], count: int
    ) -> tuple[list[Hit], list[Call]]:
        """The `count` best of `hits` in the order of the rerank model, and its call.
        A ranking that is not each passage number exactly one time raises
        `RerankError`."""
        if not hits:
            return [], []
        passages = [f"[{number}] {hit.text}" for number, hit in enumerate(hits, 1)]
        start = time.perf_counter()
        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.config.answer_max_tokens,
            system=self.prompt.system,
            messages=[
                {"role": "user", "content": self.prompt.message(question, passages)}
            ],
            output_config={
                "effort": self.config.answer_effort,
                "format": {"type": "json_schema", "schema": self.SCHEMA},
            },
        )
        latency = round((time.perf_counter() - start) * 1000)
        usage = response.usage
        call = self.call_log.record(
            "rerank", self.model, usage.input_tokens, usage.output_tokens, latency
        )
        if response.stop_reason != "end_turn":
            raise RerankError(
                f"rerank: the ranking stopped with {response.stop_reason!r}, "
                "not 'end_turn'"
            )
        ranking = self._ranking(response, len(hits))
        return [hits[number - 1] for number in ranking[:count]], [call]

    @staticmethod
    def _ranking(response: Any, size: int) -> list[int]:
        text = "".join(block.text for block in response.content if block.type == "text")
        try:
            ranking = json.loads(text)["ranking"]
        except (json.JSONDecodeError, KeyError, TypeError) as cause:
            raise RerankError(
                f"rerank: the reply is not a JSON ranking ({type(cause).__name__})"
            ) from cause
        if (
            type(ranking) is not list
            or any(type(number) is not int for number in ranking)
            or sorted(ranking) != list(range(1, size + 1))
        ):
            raise RerankError(
                f"rerank: the ranking {ranking!r} does not give each passage number "
                f"1 to {size} exactly one time"
            )
        return ranking
