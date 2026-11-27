"""Load and check the settings of one pipeline version.

The version name selects the file `config/<version>.yaml`. The API keys come from the
environment (or a `.env` file). Every problem stops the program with a `SettingsError`
that names the cause; there are no defaults for missing values.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = REPO_ROOT / "config"
ENV_FILE = REPO_ROOT / ".env"
ENV_KEYS = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY")

Effort = Literal["low", "medium", "high", "xhigh", "max"]


class SettingsError(Exception):
    """A config file, a config value or an environment variable is missing or wrong."""


class PipelineConfig(BaseModel):
    """The parameters of one pipeline version (ARCHITECTURE.md §5)."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    chunk_size_tokens: int = Field(gt=0)
    chunk_overlap_tokens: int = Field(ge=0)
    top_k: int = Field(gt=0)
    embedding_model: str = Field(min_length=1)
    answer_model: str = Field(min_length=1)
    answer_effort: Effort
    answer_max_tokens: int = Field(gt=0)
    judge_model: str = Field(min_length=1)
    judge_effort: Effort
    judge_max_tokens: int = Field(gt=0)

    @model_validator(mode="after")
    def _overlap_smaller_than_chunk(self) -> PipelineConfig:
        if self.chunk_overlap_tokens >= self.chunk_size_tokens:
            raise ValueError(
                "chunk_overlap_tokens must be smaller than chunk_size_tokens"
            )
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
    if not path.is_file():
        raise SettingsError(f"settings: no config for version '{version}' ({path})")

    config = _parse_config(path)

    load_dotenv(env_file, override=False)
    missing = [key for key in ENV_KEYS if not os.environ.get(key)]
    if missing:
        raise SettingsError(
            f"settings: environment variable not set: {', '.join(missing)}"
        )

    settings = Settings(
        version=version,
        config_path=path,
        config=config,
        openai_api_key=os.environ["OPENAI_API_KEY"],
        anthropic_api_key=os.environ["ANTHROPIC_API_KEY"],
    )
    _log_parameters(settings)
    return settings


def _parse_config(path: Path) -> PipelineConfig:
    try:
        raw: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise SettingsError(
            f"settings: {path.name} is not valid YAML: {error}"
        ) from error
    if not isinstance(raw, dict):
        raise SettingsError(
            f"settings: {path.name} must hold a mapping of parameter names to values"
        )
    try:
        return PipelineConfig.model_validate(raw)
    except ValidationError as error:
        problems = "; ".join(
            f"{'.'.join(str(part) for part in item['loc']) or 'config'}: {item['msg']}"
            for item in error.errors()
        )
        raise SettingsError(f"settings: {path.name}: {problems}") from error


def _log_parameters(settings: Settings) -> None:
    logger.info(
        "settings: version=%s file=%s", settings.version, settings.config_path.name
    )
    for name, value in settings.config.model_dump().items():
        logger.info("settings: %s=%s", name, value)
