import importlib.util
import json
import tomllib
from datetime import UTC, datetime
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXED_NOW = datetime(2026, 11, 28, 10, 30, 0, tzinfo=UTC)
PYTHON = "python-under-test"
CHECK_COMMAND = "uv run --locked python tools/check.py unit"
SHELL_ONLY = ("export", "&&", "||", "|", ";", "$", "%", "make", "bash", "pipx")


def _load_check_module():
    spec = importlib.util.spec_from_file_location(
        "check", REPO_ROOT / "tools" / "check.py"
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("test_check: cannot load tools/check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = _load_check_module()

LINT = [PYTHON, "-m", "ruff", "check", "."]
FORMAT = [PYTHON, "-m", "ruff", "format", "--check", "."]


class FakeRunner:
    """Records each command. The step whose command starts with `failing` exits with `code`."""

    def __init__(self, failing=None, code=0):
        self.calls = []
        self.failing = failing
        self.code = code

    def __call__(self, command, cwd):
        self.calls.append(command)
        if self.failing is not None and command[: len(self.failing)] == self.failing:
            return self.code, f"output of {' '.join(command[2:])}\n"
        return 0, f"output of {' '.join(command[2:])}\n"


def _run(tmp_path, arguments, runner):
    return check.main(
        arguments, root=tmp_path, run=runner, now=lambda: FIXED_NOW, python=PYTHON
    )


@pytest.mark.parametrize("arguments", [[], ["wrong"], ["unit", "model"]])
def test_wrong_argument_prints_usage(tmp_path, capsys, arguments):
    """T-ci-01: check.py with no argument or a wrong argument exits with code 2, prints the usage, and runs no step."""
    runner = FakeRunner()
    assert _run(tmp_path, arguments, runner) == 2
    assert check.USAGE in capsys.readouterr().err
    assert runner.calls == []
    assert not (tmp_path / "test-results").exists()


@pytest.mark.parametrize(
    ("level", "pytest_command"),
    [
        ("unit", [PYTHON, "-m", "pytest", "-m", "not model and not sim"]),
        ("model", [PYTHON, "-m", "pytest", "-m", "model"]),
        ("sim", [PYTHON, "-m", "pytest", "-m", "sim"]),
        ("all", [PYTHON, "-m", "pytest"]),
    ],
)
def test_level_runs_steps_and_writes_result_file(tmp_path, level, pytest_command):
    """T-ci-02: check.py <level> runs ruff check, the ruff format check, then pytest with the markers of the level, and writes test-results/<level>-<UTC time>.txt that ends with the exit code line."""
    runner = FakeRunner()
    assert _run(tmp_path, [level], runner) == 0
    assert runner.calls == [LINT, FORMAT, pytest_command]
    name = f"{level}-20261128T103000Z.txt"
    text = (tmp_path / "test-results" / name).read_text(encoding="utf-8")
    assert "$ ruff check ." in text
    assert "$ ruff format --check ." in text
    assert "output of pytest" in text
    assert text.rstrip("\n").endswith(
        f"check.py {level}: exit code 0, result in test-results/{name}"
    )


@pytest.mark.parametrize(
    ("failing", "steps_run"),
    [
        (LINT, 1),
        (FORMAT, 2),
        ([PYTHON, "-m", "pytest"], 3),
    ],
)
def test_failure_stops_with_its_exit_code(tmp_path, failing, steps_run):
    """T-ci-03: when lint, the format check or a test fails, check.py stops at that step and exits with its non-zero code."""
    runner = FakeRunner(failing=failing, code=7)
    assert _run(tmp_path, ["unit"], runner) == 7
    assert len(runner.calls) == steps_run
    text = (tmp_path / "test-results" / "unit-20261128T103000Z.txt").read_text(
        encoding="utf-8"
    )
    assert "check.py unit: exit code 7" in text


def test_company_check_command_is_uv_only():
    """T-ci-04: the check in .claude/claude-files.json is the uv command and has no shell-only syntax, so it runs in bash, sh and cmd.exe."""
    text = (REPO_ROOT / ".claude" / "claude-files.json").read_text(encoding="utf-8")
    command = json.loads(text)["check"]
    assert command == CHECK_COMMAND
    for forbidden in SHELL_ONLY:
        assert forbidden not in command


def test_pyproject_requires_uv_version():
    """T-ci-05: pyproject.toml requires uv 0.13.9 or newer, the version that wrote uv.lock."""
    text = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    pyproject = tomllib.loads(text)
    assert pyproject["tool"]["uv"]["required-version"] == ">=0.13.9"
