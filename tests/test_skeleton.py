import tomllib
from pathlib import Path

import ragdemo

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_package_imports_with_project_version():
    """T-skeleton-01: the installed package imports and reports the project version."""
    text = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    pyproject = tomllib.loads(text)
    assert ragdemo.__version__ == pyproject["project"]["version"]
