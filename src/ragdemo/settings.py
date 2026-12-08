"""Load and check the settings of one pipeline version.

The version name selects the file `config/<version>.yaml`. The API keys come from the
environment (or a `.env` file). Every problem stops the program with a `SettingsError`
that names the cause. A missing value is an error, except the 8 fix keys, which
default to "off" (ARCHITECTURE.md §5.5, D-new-fixes-05), `answer_thinking`, which
defaults to null (no `thinking` field in the request, D-new-fixedv2-08), and the 3
`context_` keys, which default to null (no search lines, D-new-fixedv2-10).
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, model_validator

from ragdemo.files import REPO_ROOT, read_yaml_model

logger = logging.getLogger(__name__)

CONFIG_DIR = REPO_ROOT / "config"
ENV_FILE = REPO_ROOT / ".env"
ENV_KEYS = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY")

Effort = Literal["low", "medium", "high", "xhigh", "max"]
# The thinking settings that turn the thinking off (ARCHITECTURE.md §2.38): "disabled"
# for Claude Haiku 5.5, "between_tools" (no thinking before the reply) for Claude
# Sonnet 5.5. The provider accepts both only at effort "high" or lower.
Thinking = Literal["disabled", "between_tools"]
THINKING_EFFORTS = ("low", "medium", "high")
# Where the search line of each chunk is used (fix10, ARCHITECTURE.md §2.40): the
# text of the vector search, the text of the keyword search, or both.
ContextUse = Literal["vector", "keyword", "both"]


class SettingsError(Exception):
    """A config file, a config value or an environment variable is missing or wrong."""


class PipelineConfig(BaseModel):
    """The parameters of one pipeline version (ARCHITECTURE.md §5)."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    chunk_size_tokens: int = Field(gt=0)
    chunk_overlap_tokens: int = Field(ge=0)
    # The fix keys default to "off", so that config/baseline.yaml keeps the bytes
    # of its committed runs (the runner compares the sha256 of the config file,
    # D-new-fixes-05). The fix configs and the frozen config/fixed.yaml write each
    # key out (T-fix1-12, D-new-fixedv1-07).
    chunker: Literal["fixed", "sections"] = "fixed"
    chunk_min_tokens: int | None = Field(default=None, gt=0)
    region_filter: bool = False
    fusion_candidates: int | None = Field(default=None, gt=0)
    fusion_k: int | None = Field(default=None, gt=0)
    rerank_model: str | None = Field(default=None, min_length=1)
    rerank_candidates: int | None = Field(default=None, gt=0)
    prompt: Literal[
        "baseline", "grounded", "grounded-v2", "grounded-v3", "grounded-v4"
    ] = "baseline"
    top_k: int = Field(gt=0)
    embedding_model: str = Field(min_length=1)
    answer_model: str = Field(min_length=1)
    answer_effort: Effort
    # Null: no `thinking` field (the model default); the configs before fix9 do not
    # write the key, so they keep their bytes (D-new-fixedv2-08).
    answer_thinking: Thinking | None = None
    # Null: no search lines; the configs before fix10 do not write the 3 keys, so
    # they keep their bytes (D-new-fixedv2-10).
    context_model: str | None = Field(default=None, min_length=1)
    context_use: ContextUse | None = None
    context_max_tokens: int | None = Field(default=None, gt=0)
    answer_max_tokens: int = Field(gt=0)
    embedding_batch_size: int = Field(gt=0)
    api_max_retries: Literal[0]
    api_timeout_seconds: int = Field(gt=0)

    @model_validator(mode="after")
    def _overlap_smaller_than_chunk(self) -> PipelineConfig:
        if self.chunk_overlap_tokens >= self.chunk_size_tokens:
            raise ValueError(
                "chunk_overlap_tokens must be smaller than chunk_size_tokens"
            )
        return self

    @model_validator(mode="after")
    def _minimum_only_for_sections(self) -> PipelineConfig:
        if (self.chunker == "sections") != (self.chunk_min_tokens is not None):
            raise ValueError(
                "chunk_min_tokens must be a number for chunker 'sections' and null "
                "for chunker 'fixed'"
            )
        return self

    @model_validator(mode="after")
    def _region_filter_needs_sections(self) -> PipelineConfig:
        if self.region_filter and self.chunker != "sections":
            raise ValueError(
                "region_filter needs chunker 'sections' (only its chunks have a region)"
            )
        return self

    @model_validator(mode="after")
    def _fusion_values_together(self) -> PipelineConfig:
        if (self.fusion_candidates is None) != (self.fusion_k is None):
            raise ValueError(
                "fusion_candidates and fusion_k must both be numbers (hybrid search) "
                "or both be null"
            )
        if self.fusion_candidates is not None and self.fusion_candidates < self.top_k:
            raise ValueError("fusion_candidates must not be smaller than top_k")
        return self

    @model_validator(mode="after")
    def _thinking_off_needs_effort_high_or_lower(self) -> PipelineConfig:
        if (
            self.answer_thinking is not None
            and self.answer_effort not in THINKING_EFFORTS
        ):
            raise ValueError(
                f"answer_thinking {self.answer_thinking!r} needs answer_effort "
                "'high' or lower"
            )
        return self

    @model_validator(mode="after")
    def _context_values_together(self) -> PipelineConfig:
        values = (self.context_model, self.context_use, self.context_max_tokens)
        if any(value is None for value in values) != all(
            value is None for value in values
        ):
            raise ValueError(
                "context_model, context_use and context_max_tokens must all be set "
                "(search lines) or all be null"
            )
        if self.context_use in ("keyword", "both") and self.fusion_k is None:
            raise ValueError(
                f"context_use {self.context_use!r} needs the keyword search "
                "(fusion_candidates and fusion_k)"
            )
        return self

    @model_validator(mode="after")
    def _rerank_values_together(self) -> PipelineConfig:
        if (self.rerank_model is None) != (self.rerank_candidates is None):
            raise ValueError(
                "rerank_model and rerank_candidates must both be set (rerank) or "
                "both be null"
            )
        if self.rerank_candidates is not None and self.rerank_candidates < self.top_k:
            raise ValueError("rerank_candidates must not be smaller than top_k")
        return self


@dataclass(frozen=True)
class Settings:
    """Validated settings: the config of one version plus the API keys."""

    version: str
    config_path: Path
    config: PipelineConfig
    openai_api_key: str = field(repr=False)
    anthropic_api_key: str = field(repr=False)


def load(
    version: str, config_dir: Path = CONFIG_DIR, env_file: Path = ENV_FILE
) -> Settings:
    """Load `config_dir/<version>.yaml` and the API keys, check them, log them."""
    path = config_dir / f"{version}.yaml"
    config = load_config(version, config_dir)

    load_dotenv(env_file, override=False)
    missing = [key for key in ENV_KEYS if not os.environ.get(key)]
    if missing:
        raise SettingsError(
            f"settings: environment variable not set: {', '.join(missing)}"
        )

    return Settings(
        version=version,
        config_path=path,
        config=config,
        openai_api_key=os.environ["OPENAI_API_KEY"],
        anthropic_api_key=os.environ["ANTHROPIC_API_KEY"],
    )


def api_key(name: str, env_file: Path = ENV_FILE) -> str:
    """One API key from the environment (or `.env`), for a program that has no
    version config (the judge, ARCHITECTURE.md §2.19)."""
    load_dotenv(env_file, override=False)
    value = os.environ.get(name)
    if not value:
        raise SettingsError(f"settings: environment variable not set: {name}")
    return value


def load_config(version: str, config_dir: Path = CONFIG_DIR) -> PipelineConfig:
    """Load `config_dir/<version>.yaml`, check it, log it. It needs no API key."""
    path = config_dir / f"{version}.yaml"
    if not path.is_file():
        raise SettingsError(f"settings: no config for version '{version}' ({path})")

    config = read_yaml_model(
        path, PipelineConfig, f"settings: {path.name}", SettingsError
    )
    logger.info("settings: version=%s file=%s", version, path.name)
    for name, value in config.model_dump().items():
        logger.info("settings: %s=%s", name, value)
    return config
