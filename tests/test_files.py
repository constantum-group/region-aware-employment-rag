import hashlib

import pytest
from pydantic import BaseModel, ConfigDict

from ragdemo.files import REPO_ROOT, parse_json, read_yaml_model, sha256, write_atomic


class Sample(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    size: int


def test_repo_root_and_sha256():
    """T-files-01: Shared helpers contract (ARCHITECTURE.md §2.5): the repository root
    and the SHA-256 hex digest."""
    assert (REPO_ROOT / "pyproject.toml").is_file()
    assert sha256(b"abc") == hashlib.sha256(b"abc").hexdigest()


def test_write_atomic_writes_over_an_old_tmp_file(tmp_path):
    """T-files-02: Shared helpers contract: an atomic write leaves no `.tmp` file and
    writes over an old one."""
    target = tmp_path / "page.html"
    (tmp_path / "page.html.tmp").write_bytes(b"old part")
    write_atomic(target, b"new")
    assert target.read_bytes() == b"new"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["page.html"]


@pytest.mark.parametrize("data", [b"{not json", b"\xff\xfe"])
def test_parse_json_errors_use_the_callers_class_and_context(data):
    """T-files-03: Shared helpers contract: text that is not UTF-8 JSON raises the
    caller's error class with the caller's context."""
    with pytest.raises(RuntimeError, match=r"^fetch: page\.json: not valid JSON \("):
        parse_json(data, "fetch: page.json", RuntimeError)
    assert parse_json(b'{"a": 1}', "fetch: page.json", RuntimeError) == {"a": 1}


@pytest.mark.parametrize(
    ("text", "cause"),
    [
        (None, "file not found"),
        ("size: [1\n", "not valid YAML"),
        ("- size\n", "must hold a mapping of names to values"),
        ("size: '4'\n", "size: Input should be a valid integer"),
        ("size: 4\nother: 1\n", "other: Extra inputs are not permitted"),
    ],
)
def test_read_yaml_model_errors(tmp_path, text, cause):
    """T-files-04: Shared helpers contract: a missing file, bad YAML, a non-mapping
    and a refused value raise the caller's error with the context and the cause."""
    path = tmp_path / "sample.yaml"
    if text is not None:
        path.write_text(text, encoding="utf-8")
    with pytest.raises(RuntimeError, match=rf"^mod: sample\.yaml: {cause}"):
        read_yaml_model(path, Sample, "mod: sample.yaml", RuntimeError)


def test_read_yaml_model_returns_the_model(tmp_path):
    """T-files-05: Shared helpers contract: a good file gives the checked model."""
    path = tmp_path / "sample.yaml"
    path.write_text("size: 4\n", encoding="utf-8")
    assert read_yaml_model(path, Sample, "mod: sample.yaml", RuntimeError) == Sample(
        size=4
    )
