"""File helpers that the modules share: the repository root, hashes, atomic writes,
and the checked reading of JSON and YAML.

Each helper raises the error class of its caller, with the caller's context text
first ("<module>: <file or URL>"), so each error message gives the module and the
cause (RULES.md §7). The contract is in ARCHITECTURE.md §2.5.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, TypeVar

import yaml
from pydantic import BaseModel, ValidationError

REPO_ROOT = Path(__file__).resolve().parents[2]

Model = TypeVar("Model", bound=BaseModel)


def sha256(data: bytes) -> str:
    """The SHA-256 of `data`, as lowercase hex."""
    return hashlib.sha256(data).hexdigest()


def write_atomic(path: Path, data: bytes) -> None:
    """Write `data` to `<path>.tmp`, then rename it to `path`.

    A stopped write leaves no incomplete file with the final name. An old `.tmp`
    file is written over.
    """
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    os.replace(temporary, path)


def parse_json(data: bytes, context: str, error: type[Exception]) -> Any:
    """The JSON value in `data`. Text that is not UTF-8 JSON raises `error`."""
    try:
        return json.loads(data)
    except ValueError as cause:
        raise error(f"{context}: not valid JSON ({cause})") from cause


def read_yaml_model(
    path: Path, model: type[Model], context: str, error: type[Exception]
) -> Model:
    """Read a YAML mapping from `path` and check it with `model`.

    A missing file, YAML that is not valid, a value that is not a mapping, or a
    mapping that `model` refuses raises `error` with each problem.
    """
    if not path.is_file():
        raise error(f"{context}: file not found ({path})")
    try:
        raw: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as cause:
        raise error(f"{context}: not valid YAML: {cause}") from cause
    if not isinstance(raw, dict):
        raise error(f"{context}: must hold a mapping of names to values")
    try:
        return model.model_validate(raw)
    except ValidationError as cause:
        raise error(f"{context}: {problems(cause)}") from cause


def problems(cause: ValidationError) -> str:
    """Each problem of a pydantic `ValidationError` as `key: message`, on one line."""
    return "; ".join(
        f"{'.'.join(str(part) for part in item['loc']) or 'config'}: {item['msg']}"
        for item in cause.errors()
    )
