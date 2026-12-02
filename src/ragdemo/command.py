"""The shared entry point of the project commands (`python -m ragdemo.<module>`).

The contract is in ARCHITECTURE.md §2.5.
"""

from __future__ import annotations

import logging
import sys
from collections.abc import Callable

USAGE_EXIT_CODE = 2
ERROR_EXIT_CODE = 1


def run_command(
    arguments: list[str],
    usage: str,
    run: Callable[[], object],
    error: type[Exception] | tuple[type[Exception], ...],
    logger: logging.Logger,
) -> int:
    """Run a command that takes no arguments. Return its exit code.

    An argument prints `usage` on stderr and gives exit code 2, before `run` starts.
    An `error` (one class or a tuple of classes) from `run` is logged and gives
    exit code 1. Other errors are not caught.
    """
    if arguments:
        print(usage, file=sys.stderr)
        return USAGE_EXIT_CODE
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        run()
    except error as problem:
        logger.error("%s", problem)
        return ERROR_EXIT_CODE
    return 0
