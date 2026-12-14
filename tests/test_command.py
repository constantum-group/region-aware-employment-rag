import logging

import pytest

from ragdemo.command import (
    ERROR_EXIT_CODE,
    USAGE_EXIT_CODE,
    UniqueValues,
    command_parser,
    run_command,
)

LOGGER = logging.getLogger("ragdemo.test_command")


def test_argument_prints_usage_and_does_not_run(capsys):
    """T-command-01: Command contract (ARCHITECTURE.md §2.5): a wrong argument prints
    the usage and the cause on stderr and gives exit code 2, before the run starts."""
    runs = []
    code = run_command(
        ["--all"], command_parser("ragdemo.x"), runs.append, LookupError, LOGGER
    )
    assert code == USAGE_EXIT_CODE == 2
    error = capsys.readouterr().err
    assert error.startswith("usage: uv run --locked python -m ragdemo.x [-h]")
    assert "unrecognized arguments: --all" in error
    assert runs == []


def test_error_is_logged_with_exit_code_1(caplog):
    """T-command-02: Command contract: the caller's error is logged; exit code 1."""

    def run(parsed):
        raise LookupError("mod: page: cause")

    parser = command_parser("ragdemo.x")
    assert run_command([], parser, run, LookupError, LOGGER) == ERROR_EXIT_CODE == 1
    assert "mod: page: cause" in caplog.text


def test_good_run_and_other_errors():
    """T-command-03: Command contract: a good run gives exit code 0; a different
    error is not caught."""
    parser = command_parser("ragdemo.x")
    assert run_command([], parser, lambda parsed: None, LookupError, LOGGER) == 0

    def run(parsed):
        raise ValueError("bug")

    with pytest.raises(ValueError):
        run_command([], parser, run, LookupError, LOGGER)


def test_unique_values(capsys):
    """T-command-04: Command contract: a list argument with `UniqueValues` refuses a
    value given two times with exit code 2, and passes distinct values to `run`."""
    parser = command_parser("ragdemo.x")
    parser.add_argument("sets", metavar="SET", nargs="+", action=UniqueValues)
    seen = []
    assert run_command(["a", "a"], parser, seen.append, LookupError, LOGGER) == 2
    assert "each SET can be given only once" in capsys.readouterr().err
    assert run_command(["a", "b"], parser, seen.append, LookupError, LOGGER) == 0
    assert seen[0].sets == ["a", "b"]
