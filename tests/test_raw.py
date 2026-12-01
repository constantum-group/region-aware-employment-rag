import json

import pytest

from ragdemo.files import sha256
from ragdemo.ingest.raw import (
    RawFile,
    RawStoreError,
    SavedPage,
    load_page,
    meta_path,
    save_page,
)

URL = "https://www.gov.uk/example-guide"


def save(folder):
    save_page(
        folder,
        url=URL,
        region="GB",
        slug="example-guide",
        fetched_at="2026-11-29T15:00:00Z",
        attempts=2,
        files=[
            RawFile("example-guide.json", URL + ".api", "application/json", b"{}"),
            RawFile(
                "example-guide.calendar.json", URL + ".json", "application/json", b"[]"
            ),
        ],
    )


def test_save_then_load(tmp_path):
    """T-raw-01: Raw page store contract (ARCHITECTURE.md §2.5): the files and the
    `.meta.json` file of a page; `load_page` gives them back."""
    folder = tmp_path / "GB"
    save(folder)
    meta = json.loads(meta_path(folder, "example-guide").read_text(encoding="utf-8"))
    assert meta == {
        "url": URL,
        "region": "GB",
        "slug": "example-guide",
        "fetched_at": "2026-11-29T15:00:00Z",
        "attempts": 2,
        "files": [
            {
                "name": "example-guide.json",
                "source_url": URL + ".api",
                "content_type": "application/json",
                "bytes": 2,
                "sha256": sha256(b"{}"),
            },
            {
                "name": "example-guide.calendar.json",
                "source_url": URL + ".json",
                "content_type": "application/json",
                "bytes": 2,
                "sha256": sha256(b"[]"),
            },
        ],
    }
    assert load_page(folder, "example-guide") == SavedPage(
        URL,
        "GB",
        "example-guide",
        "2026-11-29T15:00:00Z",
        {"example-guide.json": b"{}", "example-guide.calendar.json": b"[]"},
    )
    assert not list(folder.glob("*.tmp"))


def _edit_meta(folder, change):
    path = meta_path(folder, "example-guide")
    meta = json.loads(path.read_text(encoding="utf-8"))
    change(meta)
    path.write_text(json.dumps(meta), encoding="utf-8")


@pytest.mark.parametrize(
    ("change", "cause"),
    [
        (
            lambda d: (d / "example-guide.json").write_bytes(b"[1]"),
            "example-guide.json: the sha256 does not agree with example-guide.meta.json",
        ),
        (
            lambda d: (d / "example-guide.json").unlink(),
            "example-guide.json: the file is missing",
        ),
        (
            lambda d: meta_path(d, "example-guide").write_text("{no"),
            "example-guide.meta.json: not valid JSON",
        ),
        (
            lambda d: meta_path(d, "example-guide").write_text("[]"),
            "example-guide.meta.json: not a JSON object",
        ),
        (
            lambda d: _edit_meta(d, lambda m: m.pop("fetched_at")),
            "example-guide.meta.json: no 'fetched_at'",
        ),
        (
            lambda d: _edit_meta(d, lambda m: m.update(region="NI")),
            "region NI and slug example-guide do not agree with data/raw/GB/example-guide",
        ),
        (
            lambda d: _edit_meta(d, lambda m: m["files"][0].pop("sha256")),
            "'files' is not a list of entries with 'name' and 'sha256'",
        ),
    ],
)
def test_load_errors(tmp_path, change, cause):
    """T-raw-02: Raw page store contract: a changed, missing or unreadable file, or a
    `.meta.json` file with a missing key or the wrong region, raises `RawStoreError`
    with the cause."""
    folder = tmp_path / "GB"
    save(folder)
    change(folder)
    with pytest.raises(RawStoreError, match=cause):
        load_page(folder, "example-guide")
