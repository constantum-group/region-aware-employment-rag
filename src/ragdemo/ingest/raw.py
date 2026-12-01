"""The raw page store: `data/raw/<region>/` with the files of each page and its
`<slug>.meta.json` file.

The fetcher writes pages with `save_page`. The fetcher and the parser read them with
`load_page`, which checks the `.meta.json` file and the `sha256` of each file. The
contract is in ARCHITECTURE.md §2.5.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, get_args

from ragdemo.files import REPO_ROOT, parse_json, sha256, write_atomic

RAW_DIR = REPO_ROOT / "data" / "raw"
Region = Literal["GB", "NI"]
REGIONS: tuple[Region, ...] = get_args(Region)
META_KEYS = ("url", "region", "slug", "fetched_at", "attempts", "files")


class RawStoreError(Exception):
    """A saved page cannot be read, or it does not agree with its `.meta.json` file.

    The text is the cause only. The caller adds its module name and the page.
    """


@dataclass(frozen=True)
class RawFile:
    """One response of a page, as the fetcher got it."""

    name: str
    source_url: str
    content_type: str
    data: bytes


@dataclass(frozen=True)
class SavedPage:
    """A page of the store, with the bytes of each file (checked against `sha256`)."""

    url: str
    region: Region
    slug: str
    fetched_at: str
    files: dict[str, bytes]


def meta_path(folder: Path, slug: str) -> Path:
    return folder / f"{slug}.meta.json"


def save_page(
    folder: Path,
    *,
    url: str,
    region: Region,
    slug: str,
    fetched_at: str,
    attempts: int,
    files: list[RawFile],
) -> None:
    """Write the files of a page, then its `.meta.json` file (written last)."""
    folder.mkdir(parents=True, exist_ok=True)
    entries = []
    for raw_file in files:
        write_atomic(folder / raw_file.name, raw_file.data)
        entries.append(
            {
                "name": raw_file.name,
                "source_url": raw_file.source_url,
                "content_type": raw_file.content_type,
                "bytes": len(raw_file.data),
                "sha256": sha256(raw_file.data),
            }
        )
    meta = {
        "url": url,
        "region": region,
        "slug": slug,
        "fetched_at": fetched_at,
        "attempts": attempts,
        "files": entries,
    }
    text = json.dumps(meta, indent=2, ensure_ascii=False) + "\n"
    write_atomic(meta_path(folder, slug), text.encode("utf-8"))


def load_page(folder: Path, slug: str) -> SavedPage:
    """Read and check the page `slug` of `folder` (`data/raw/<region>/`)."""
    path = meta_path(folder, slug)
    meta = parse_json(path.read_bytes(), path.name, RawStoreError)
    if not isinstance(meta, dict):
        raise RawStoreError(f"{path.name}: not a JSON object")
    for key in META_KEYS:
        if key not in meta:
            raise RawStoreError(f"{path.name}: no '{key}'")
    if meta["region"] != folder.name or meta["slug"] != slug:
        raise RawStoreError(
            f"{path.name}: region {meta['region']} and slug {meta['slug']} do not "
            f"agree with data/raw/{folder.name}/{slug}"
        )
    entries = meta["files"]
    if not isinstance(entries, list) or not all(
        isinstance(entry, dict) and {"name", "sha256"} <= entry.keys()
        for entry in entries
    ):
        raise RawStoreError(
            f"{path.name}: 'files' is not a list of entries with 'name' and 'sha256'"
        )
    files = {}
    for entry in entries:
        file_path = folder / entry["name"]
        if not file_path.is_file():
            raise RawStoreError(f"{entry['name']}: the file is missing")
        data = file_path.read_bytes()
        if sha256(data) != entry["sha256"]:
            raise RawStoreError(
                f"{entry['name']}: the sha256 does not agree with {path.name}"
            )
        files[entry["name"]] = data
    return SavedPage(meta["url"], meta["region"], slug, meta["fetched_at"], files)
