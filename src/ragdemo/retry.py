"""Retries of the model API calls of the app (RULES.md §7, exception for the app).

Only the clients that the app builds for `POST /ask/stream` retry
(`pipeline.answer_stream` with a `Retry`). `answer()` (`POST /ask`, the eval, the
score and the command line) keeps 0 retries. The contract is in ARCHITECTURE.md §2.37.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

import anthropic
import openai
from pydantic import BaseModel, ConfigDict, Field

from ragdemo.files import REPO_ROOT, read_yaml_model
from ragdemo.settings import SettingsError

logger = logging.getLogger(__name__)

APP_CONFIG = REPO_ROOT / "config" / "app.yaml"
# The clients of the pipeline call only these two resources (ARCHITECTURE.md §2.7).
RESOURCES = ("messages", "embeddings")

Result = TypeVar("Result")


class AppConfig(BaseModel):
    """The parameters of the app (ARCHITECTURE.md §5.6)."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    app_max_retries: int = Field(ge=0, le=5)
    app_retry_wait_seconds: float = Field(gt=0, le=10)
    app_versions: list[str] = Field(min_length=1)

    @classmethod
    def load(cls, path: Path = APP_CONFIG) -> AppConfig:
        """`config/app.yaml`. A missing, unknown or wrong value is a
        `SettingsError` that names the file and the key."""
        return read_yaml_model(path, cls, f"settings: {path.name}", SettingsError)


def retryable(error: Exception) -> bool:
    """True for a connection error, HTTP 429 and HTTP 5xx of the two SDKs. A
    timeout is not retried (owner, 2026-12-06): a retry after
    `api_timeout_seconds` makes the wait too long."""
    if isinstance(error, anthropic.APITimeoutError | openai.APITimeoutError):
        return False
    if isinstance(error, anthropic.APIConnectionError | openai.APIConnectionError):
        return True
    if isinstance(error, anthropic.APIStatusError | openai.APIStatusError):
        return error.status_code == 429 or error.status_code >= 500
    return False


class Retry:
    """Calls a request again after a retryable error, `max_retries` times at most.
    The wait is `wait_seconds` before the first retry and doubles after each one."""

    def __init__(
        self,
        max_retries: int,
        wait_seconds: float,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.max_retries = max_retries
        self.wait_seconds = wait_seconds
        self.sleep = sleep

    @classmethod
    def load(cls, path: Path = APP_CONFIG) -> Retry:
        """The retry of `config/app.yaml`. Each parameter goes to the log."""
        config = AppConfig.load(path)
        for name in ("app_max_retries", "app_retry_wait_seconds"):
            logger.info("retry: %s=%s", name, getattr(config, name))
        return cls(config.app_max_retries, config.app_retry_wait_seconds)

    def call(self, request: Callable[[], Result], name: str) -> Result:
        """The result of `request()`. A retryable error gives a WARNING log line
        and a new try after the wait; each other error, and the error of the last
        try, goes to the caller with no change."""
        tries = self.max_retries + 1
        for attempt in range(1, tries + 1):
            try:
                return request()
            except Exception as error:
                if attempt == tries or not retryable(error):
                    raise
                wait = self.wait_seconds * 2 ** (attempt - 1)
                logger.warning(
                    "retry: %s: try %d of %d failed (%s: %s); next try in %.1f s",
                    name,
                    attempt,
                    tries,
                    type(error).__name__,
                    error,
                    wait,
                )
                self.sleep(wait)
        raise AssertionError("retry: unreachable")  # the loop returns or raises

    def wrap(self, client: Any) -> Retrying:
        """`client` with its `messages.create` and `embeddings.create` retried."""
        return Retrying(client, self)


class Retrying:
    """An SDK client whose `create` calls go through `Retry.call`. A streamed
    request (`stream=True`) is retried only until the SDK returns the stream: an
    error in the middle of the stream goes to the caller."""

    def __init__(self, client: Any, retry: Retry) -> None:
        sdk = type(client).__module__.split(".")[0]
        for resource in RESOURCES:
            if hasattr(client, resource):
                setattr(
                    self,
                    resource,
                    _RetriedCreate(
                        getattr(client, resource), retry, f"{sdk} {resource}"
                    ),
                )


class _RetriedCreate:
    """The `create` of one SDK resource, through `Retry.call`."""

    def __init__(self, resource: Any, retry: Retry, name: str) -> None:
        self.resource = resource
        self.retry = retry
        self.name = name

    def create(self, **request: Any) -> Any:
        return self.retry.call(lambda: self.resource.create(**request), self.name)
