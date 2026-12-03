"""Judge client: the model call of the judge core, with a call log line and a cache.

Cards RAG 5.2, 5.6, 5.7. The contract is in ARCHITECTURE.md §2.19. `complete` is
the `Complete` function of the judge core (`judge.py`): one system text and one user
text in, the reply text out.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar

from openai import OpenAI

from ragdemo.costs import CallLog
from ragdemo.files import REPO_ROOT, sha256, write_atomic

if TYPE_CHECKING:  # score.py imports this module; the type is only for annotations
    from ragdemo.eval.score import EvalConfig

logger = logging.getLogger(__name__)


class JudgeClientError(Exception):
    """The judge model did not give a complete reply. The text gives the module and
    the cause."""


class JudgeClient:
    """Sends one judge prompt to the judge model. A reply that is in the cache costs
    no call (R-14): a second score of the same run is free."""

    FOLDER: ClassVar[Path] = REPO_ROOT / "cache" / "judge"

    def __init__(self, client: Any, config: EvalConfig, call_log: CallLog) -> None:
        self.client = client
        self.config = config
        self.call_log = call_log
        self.calls = 0
        self.hits = 0

    @classmethod
    def connect(
        cls, config: EvalConfig, api_key: str, call_log: CallLog
    ) -> JudgeClient:
        """A judge client with the OpenAI client: no retry (RULES.md §7,
        D-new-libraries-06), the timeout of `config`."""
        client = OpenAI(
            api_key=api_key, max_retries=0, timeout=config.judge_timeout_seconds
        )
        return cls(client, config, call_log)

    def complete(self, system: str, user: str) -> str:
        """The reply text of the judge model. One API call and one call log line,
        or no call when the reply is in the cache. A reply that is not complete
        raises `JudgeClientError` after its call log line, and is not cached."""
        path = self.cache_path(system, user)
        if path.is_file():
            self.hits += 1
            logger.info("judge_client: reply from the cache: %s", path.name)
            return path.read_text(encoding="utf-8")

        model = self.config.judge_model
        start = time.perf_counter()
        response = self.client.responses.create(
            model=model,
            instructions=system,
            input=user,
            reasoning={"effort": self.config.judge_effort},
            max_output_tokens=self.config.judge_max_tokens,
        )
        latency = round((time.perf_counter() - start) * 1000)
        usage = response.usage
        self.call_log.record(
            "judge", model, usage.input_tokens, usage.output_tokens, latency
        )
        self.calls += 1
        if response.status != "completed":
            raise JudgeClientError(
                f"judge_client: the reply stopped with status {response.status!r} "
                f"({response.incomplete_details}), not 'completed' "
                f"(judge_max_tokens={self.config.judge_max_tokens})"
            )
        text = response.output_text
        if not text.strip():
            raise JudgeClientError("judge_client: the reply has no text")
        self.FOLDER.mkdir(parents=True, exist_ok=True)
        write_atomic(path, text.encode("utf-8"))
        logger.info("judge_client: API call, reply cached as %s", path.name)
        return text

    def cache_path(self, system: str, user: str) -> Path:
        """The cache file of one prompt: the key is the model, the effort, the
        system text and the user text."""
        key = json.dumps(
            [self.config.judge_model, self.config.judge_effort, system, user]
        )
        return self.FOLDER / f"{sha256(key.encode('utf-8'))}.txt"
