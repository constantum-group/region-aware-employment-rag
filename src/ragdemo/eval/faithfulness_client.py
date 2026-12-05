"""Faithfulness client: the Chat Completions call that Ragas makes, with a call log
line and a cache.

Card RAG 5.3. The contract is in ARCHITECTURE.md §2.20. `create` is the `Create`
function of `faithfulness.py`: one request in, one `ChatCompletion` out. The request
goes to the API with no change (the keys: ARCHITECTURE.md §2.20, T-faith-07).
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar

from openai import OpenAI
from openai.types.chat import ChatCompletion
from pydantic import ValidationError

from ragdemo.costs import CallLog
from ragdemo.files import REPO_ROOT, sha256, write_atomic

if TYPE_CHECKING:  # score.py imports this module; the type is only for annotations
    from ragdemo.eval.score import EvalConfig

logger = logging.getLogger(__name__)

# The token limit changes only whether a reply is complete, so it is not in the key.
NOT_IN_KEY = ("max_completion_tokens", "max_tokens")


class FaithfulnessClientError(Exception):
    """A cache file or a reply that the client cannot use. The text gives the
    module and the cause."""


class FaithfulnessClient:
    """Sends one Ragas request to the judge model. A reply that is in the cache
    costs no call (R-14): a second score of the same run is free."""

    FOLDER: ClassVar[Path] = REPO_ROOT / "cache" / "faithfulness"

    def __init__(self, client: Any, call_log: CallLog) -> None:
        self.client = client
        self.call_log = call_log
        self.calls = 0
        self.hits = 0

    @classmethod
    def connect(
        cls, config: EvalConfig, api_key: str, call_log: CallLog
    ) -> FaithfulnessClient:
        """A client with the OpenAI client: no retry (RULES.md §7,
        D-new-libraries-06), the judge timeout of `config`."""
        client = OpenAI(
            api_key=api_key, max_retries=0, timeout=config.judge_timeout_seconds
        )
        return cls(client, call_log)

    def create(self, **request: Any) -> ChatCompletion:
        """The reply to one Ragas request. One API call and one call log line, or
        no call when the reply is in the cache. A reply with a finish reason that
        is not "stop" is returned (`faithfulness.py` stops on it) and not cached."""
        path = self.cache_path(request)
        if path.is_file():
            self.hits += 1
            logger.info("faithfulness_client: reply from the cache: %s", path.name)
            try:
                return ChatCompletion.model_validate_json(path.read_bytes())
            except ValidationError as cause:
                raise FaithfulnessClientError(
                    f"faithfulness_client: the cache file {path.name} is not a reply "
                    f"(delete it to ask again): {cause.error_count()} errors"
                ) from cause

        start = time.perf_counter()
        response = self.client.chat.completions.create(**request)
        latency = round((time.perf_counter() - start) * 1000)
        usage = response.usage
        if usage is None:
            raise FaithfulnessClientError(
                "faithfulness_client: the reply has no token usage, so the call "
                "cannot go into the call log"
            )
        self.call_log.record(
            "judge",
            request["model"],
            usage.prompt_tokens,
            usage.completion_tokens,
            latency,
        )
        self.calls += 1
        if response.choices[0].finish_reason == "stop":
            self.FOLDER.mkdir(parents=True, exist_ok=True)
            write_atomic(path, response.model_dump_json().encode("utf-8"))
            logger.info("faithfulness_client: API call, reply cached as %s", path.name)
        return response

    def cache_path(self, request: dict[str, Any]) -> Path:
        """The cache file of one request: the key is the request without the token
        limit."""
        key = {name: value for name, value in request.items() if name not in NOT_IN_KEY}
        text = json.dumps(key, sort_keys=True, ensure_ascii=False)
        return self.FOLDER / f"{sha256(text.encode('utf-8'))}.json"
