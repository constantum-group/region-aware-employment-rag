"""Run the project check for one test level: lint, format check, then the tests.

Usage: uv run --locked python tools/check.py [unit|model|sim|all]

One command for every machine: it has no shell syntax, so it runs the same in bash,
sh and cmd.exe, on Linux, macOS and Windows (D-new-ci-08, ARCHITECTURE.md §6.1).
The output goes to the screen and to test-results/<level>-<UTC time>.txt.
The first step that fails stops the check. Its exit code is the exit code of the check.
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import TextIO

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_FOLDER = "test-results"
USAGE = "usage: uv run --locked python tools/check.py [unit|model|sim|all]"
USAGE_EXIT_CODE = 2

# The pytest marker expression of each test level (D-new-ci-05). None selects every test.
MARKERS: dict[str, str | None] = {
    "unit": "not model and not sim",
    "model": "model",
    "sim": "sim",
    "all": None,
}

Step = tuple[str, list[str]]
Runner = Callable[[list[str], Path], tuple[int, str]]


def steps(level: str, python: str) -> list[Step]:
    """The steps of one level, in order: a label for the result file and the command."""
    markers = MARKERS[level]
    pytest_label = "pytest" if markers is None else f'pytest -m "{markers}"'
    pytest_command = [python, "-m", "pytest"]
    if markers is not None:
        pytest_command += ["-m", markers]
    return [
        ("ruff check .", [python, "-m", "ruff", "check", "."]),
        ("ruff format --check .", [python, "-m", "ruff", "format", "--check", "."]),
        (pytest_label, pytest_command),
    ]


def run_step(command: list[str], cwd: Path) -> tuple[int, str]:
    """Run one step and return its exit code and its combined output."""
    result = subprocess.run(
        command,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONUTF8": "1"},
        check=False,
    )
    return result.returncode, result.stdout


def _emit(text: str, result_file: TextIO) -> None:
    print(text)
    result_file.write(text + "\n")


def main(
    arguments: list[str],
    *,
    root: Path = REPO_ROOT,
    run: Runner = run_step,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    python: str = sys.executable,
) -> int:
    if len(arguments) != 1 or arguments[0] not in MARKERS:
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT_CODE
    level = arguments[0]

    results = root / RESULTS_FOLDER
    results.mkdir(exist_ok=True)
    path = results / f"{level}-{now():%Y%m%dT%H%M%SZ}.txt"
    exit_code = 0
    with path.open("w", encoding="utf-8", newline="\n") as result_file:
        for label, command in steps(level, python):
            _emit(f"$ {label}", result_file)
            exit_code, output = run(command, root)
            if output:
                _emit(output.rstrip("\n"), result_file)
            if exit_code != 0:
                break
        relative = path.relative_to(root).as_posix()
        _emit(
            f"check.py {level}: exit code {exit_code}, result in {relative}",
            result_file,
        )
    return exit_code


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main(sys.argv[1:]))
