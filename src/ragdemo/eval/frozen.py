"""The freeze check of the test set (card RAG 3.8, brief §5.7).

Usage: uv run --locked python -m ragdemo.eval.frozen

`eval/frozen.sha256` holds the SHA-256 of `questions/test.jsonl` at the tag
`test-set-frozen`, in the `sha256sum` format; `eval/frozen-test-v2.sha256` does the
same for `questions/test-v2.jsonl` (card RAG 12.6). `check_frozen` stops with an
error when the file does not agree. The eval runner calls it before each run on a
test set. The contract is in ARCHITECTURE.md §2.10.
"""

from __future__ import annotations

import logging
import re
import sys
from pathlib import Path

from ragdemo.command import command_parser, run_command
from ragdemo.files import REPO_ROOT, sha256

logger = logging.getLogger(__name__)

FROZEN_FILES = {
    "test": (Path("eval") / "frozen.sha256", Path("questions") / "test.jsonl"),
    "test-v2": (
        Path("eval") / "frozen-test-v2.sha256",
        Path("questions") / "test-v2.jsonl",
    ),
}
PARSER = command_parser("ragdemo.eval.frozen")
USAGE = PARSER.format_usage().strip()


class FrozenError(Exception):
    """The test set does not agree with `eval/frozen.sha256`, or a file is missing
    or not correct. The text gives the file and the cause."""


def check_frozen(root: Path = REPO_ROOT, set_name: str = "test") -> str:
    """Return the SHA-256 of the question file of `set_name` when it agrees with
    its hash file. Raise `FrozenError` when it does not."""
    if set_name not in FROZEN_FILES:
        raise FrozenError(f"frozen: {set_name!r} is not a frozen test set")
    frozen_file, test_file = FROZEN_FILES[set_name]
    frozen_label = frozen_file.as_posix()
    test_label = test_file.as_posix()
    frozen_path = root / frozen_file
    test_path = root / test_file
    # One line of `sha256sum <question file>`: the hash, a space, a space or a "*"
    # (binary mode), then the path.
    pattern = re.compile(r"(?P<hash>[0-9a-f]{64}) [ *]" + re.escape(test_label))
    if not frozen_path.is_file():
        raise FrozenError(
            f"frozen: {frozen_label}: file not found (the test set is not frozen)"
        )
    if not test_path.is_file():
        raise FrozenError(f"frozen: {test_label}: file not found")
    lines = frozen_path.read_text(encoding="utf-8").splitlines()
    match = pattern.fullmatch(lines[0]) if len(lines) == 1 else None
    if match is None:
        raise FrozenError(
            f"frozen: {frozen_label}: must be one line "
            f"'<sha256>  {test_label}' (the output of sha256sum)"
        )
    expected = match["hash"]
    actual = sha256(test_path.read_bytes())
    if actual != expected:
        raise FrozenError(
            f"frozen: {test_label} changed after the freeze: sha256 {actual}, "
            f"{frozen_label} gives {expected}"
        )
    return actual


def _run(root: Path) -> None:
    digest = check_frozen(root)
    frozen_file, test_file = FROZEN_FILES["test"]
    logger.info(
        "frozen: %s agrees with %s (sha256 %s)",
        test_file.as_posix(),
        frozen_file.as_posix(),
        digest,
    )


def main(arguments: list[str], *, root: Path = REPO_ROOT) -> int:
    return run_command(
        arguments, PARSER, lambda parsed: _run(root), FrozenError, logger
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
