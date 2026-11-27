import os
import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.fixture
def run_check(tmp_path):
    """Runs check.sh in a temporary folder. A stub `make` prints its arguments and fails only for the target in `failing`."""
    script = Path(__file__).resolve().parents[1] / "check.sh"
    bash = shutil.which("bash")
    if bash is None:
        raise RuntimeError("test_check_script: bash is not on PATH")
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    stub = stubs / "make"
    stub.write_text(
        '#!/bin/sh\necho "make $*"\n[ "$1" != "$STUB_FAILING_TARGET" ]\n',
        encoding="utf-8",
        newline="\n",
    )
    stub.chmod(0o755)

    def run(*arguments, failing=""):
        environment = {
            **os.environ,
            "PATH": f"{stubs}{os.pathsep}{os.environ['PATH']}",
            "STUB_FAILING_TARGET": failing,
        }
        return subprocess.run(
            [bash, str(script), *arguments],
            check=False,
            cwd=tmp_path,
            env=environment,
            capture_output=True,
            text=True,
        )

    return run


@pytest.mark.parametrize("arguments", [(), ("wrong",)])
def test_wrong_argument_prints_usage(run_check, arguments):
    """T-ci-01: check.sh with no argument or a wrong argument exits non-zero and prints the usage."""
    result = run_check(*arguments)
    assert result.returncode != 0
    assert "usage: ./check.sh [unit|model|sim|all]" in result.stderr
    assert "make" not in result.stdout


def test_unit_level_writes_result_file(run_check, tmp_path):
    """T-ci-02: check.sh unit runs the lint and the unit tests, and writes the output to test-results/unit-<UTC time>.txt."""
    result = run_check("unit")
    assert result.returncode == 0, result.stderr
    files = list((tmp_path / "test-results").glob("unit-*.txt"))
    assert len(files) == 1
    text = files[0].read_text(encoding="utf-8")
    assert "make lint" in text
    assert "make test PYTEST_ARGS=-m 'not model and not sim'" in text
    assert text.rstrip().endswith(
        "exit code 0, result in " + files[0].relative_to(tmp_path).as_posix()
    )


@pytest.mark.parametrize("target", ["lint", "test"])
def test_failure_gives_non_zero_exit(run_check, target):
    """T-ci-03: check.sh exits non-zero when the lint or a test fails."""
    result = run_check("unit", failing=target)
    assert result.returncode != 0
