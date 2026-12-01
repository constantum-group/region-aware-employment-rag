import logging

import pytest

from ragdemo.command import ERROR_EXIT_CODE, USAGE_EXIT_CODE, run_command

LOGGER = logging.getLogger("ragdemo.test_command")


def test_argument_prints_usage_and_does_not_run(capsys):
    """T-command-01: Command contract (ARCHITECTURE.md §2.5): an argument prints the
    usage on stderr and gives exit code 2, before the run starts."""
    runs = []
    code = run_command(
        ["--all"], "usage: x", lambda: runs.append(1), LookupError, LOGGER
    )
    assert code == USAGE_EXIT_CODE == 2
    assert capsys.readouterr().err.strip() == "usage: x"
    assert runs == []


def test_error_is_logged_with_exit_code_1(caplog):
    """T-command-02: Command contract: the caller's error is logged; exit code 1."""

    def run():
        raise LookupError("mod: page: cause")

    assert run_command([], "usage: x", run, LookupError, LOGGER) == ERROR_EXIT_CODE == 1
    assert "mod: page: cause" in caplog.text


def test_good_run_and_other_errors():
    """T-command-03: Command contract: a good run gives exit code 0; a different
    error is not caught."""
    assert run_command([], "usage: x", lambda: None, LookupError, LOGGER) == 0

    def run():
        raise ValueError("bug")

    with pytest.raises(ValueError):
        run_command([], "usage: x", run, LookupError, LOGGER)
