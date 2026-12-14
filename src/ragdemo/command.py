"""The shared entry point of the project commands (`python -m ragdemo.<module>`).

The contract is in ARCHITECTURE.md §2.5.
"""

from __future__ import annotations

import argparse
import logging
from collections.abc import Callable

USAGE_EXIT_CODE = 2
ERROR_EXIT_CODE = 1


def command_parser(module: str) -> argparse.ArgumentParser:
    """The argument parser of `python -m <module>`. Its usage line starts with the
    command a person types."""
    return argparse.ArgumentParser(prog=f"uv run --locked python -m {module}")


def run_command(
    arguments: list[str],
    parser: argparse.ArgumentParser,
    run: Callable[[argparse.Namespace], object],
    error: type[Exception] | tuple[type[Exception], ...],
    logger: logging.Logger,
) -> int:
    """Parse `arguments` with `parser`, then run the command. Return its exit code.

    Wrong arguments print the usage and the cause on stderr and give exit code 2,
    before `run` starts. An `error` (one class or a tuple of classes) from `run` is
    logged and gives exit code 1. Other errors are not caught.
    """
    try:
        parsed = parser.parse_args(arguments)
    except SystemExit as stop:
        # argparse ends with sys.exit: 2 for wrong arguments, 0 after --help.
        return stop.code
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        run(parsed)
    except error as problem:
        logger.error("%s", problem)
        return ERROR_EXIT_CODE
    return 0


class UniqueValues(argparse.Action):
    """An argparse action for a list argument whose values must all differ."""

    def __call__(self, parser, namespace, values, option_string=None) -> None:
        if len(set(values)) != len(values):
            parser.error(f"each {self.metavar or self.dest} can be given only once")
        setattr(namespace, self.dest, values)
