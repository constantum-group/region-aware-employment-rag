"""The freeze check of the test set (card RAG 3.8, brief §5.7).

Usage: uv run --locked python -m ragdemo.eval.frozen

`eval/frozen.sha256` holds the SHA-256 of `questions/test.jsonl` at the tag
`test-set-frozen`, in the `sha256sum` format. `check_frozen` stops with an error
when the file does not agree. The eval runner (milestone 5, card RAG 5.1) must call
it before each run on the test set. The contract is in ARCHITECTURE.md §2.10.
"""

from __future__ import annotations

import logging
import re
import sys
from pathlib import Path

from ragdemo.command import run_command
from ragdemo.files import REPO_ROOT, sha256

logger = logging.getLogger(__name__)

FROZEN_FILE = Path("eval") / "frozen.sha256"
TEST_FILE = Path("questions") / "test.jsonl"
# One line of `sha256sum questions/test.jsonl`: the hash, a space, a space or a
# "*" (binary mode), then the path.
LINE_PATTERN = re.compile(
    r"(?P<hash>[0-9a-f]{64}) [ *]" + re.escape(TEST_FILE.as_posix())
)
USAGE = "usage: uv run --locked python -m ragdemo.eval.frozen"


class FrozenError(Exception):
    """The test set does not agree with `eval/frozen.sha256`, or a file is missing
    or not correct. The text gives the file and the cause."""


def check_frozen(root: Path = REPO_ROOT) -> str:
    """Return the SHA-256 of `questions/test.jsonl` when it agrees with
    `eval/frozen.sha256`. Raise `FrozenError` when it does not."""
    frozen_label = FROZEN_FILE.as_posix()
    test_label = TEST_FILE.as_posix()
    frozen_path = root / FROZEN_FILE
    test_path = root / TEST_FILE
    if not frozen_path.is_file():
        raise FrozenError(
            f"frozen: {frozen_label}: file not found (the test set is not frozen)"
        )
    if not test_path.is_file():
        raise FrozenError(f"frozen: {test_label}: file not found")
    lines = frozen_path.read_text(encoding="utf-8").splitlines()
    match = LINE_PATTERN.fullmatch(lines[0]) if len(lines) == 1 else None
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
    logger.info(
        "frozen: %s agrees with %s (sha256 %s)",
        TEST_FILE.as_posix(),
        FROZEN_FILE.as_posix(),
        digest,
    )


def main(arguments: list[str], *, root: Path = REPO_ROOT) -> int:
    return run_command(arguments, USAGE, lambda: _run(root), FrozenError, logger)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
