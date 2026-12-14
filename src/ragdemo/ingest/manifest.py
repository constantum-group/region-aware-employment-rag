"""Write the corpus manifest `data/manifest.csv`: one row for each page, with the
hashes of its raw and processed files, and log the corpus statistics.

Usage: uv run --locked python -m ragdemo.ingest.manifest

The manifest writer reads the raw page store, the processed files of the parser and
`data/topics.csv`. It does not use the network. The contract is in
ARCHITECTURE.md §2.6.
"""

from __future__ import annotations

import csv
import io
import logging
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ragdemo.command import command_parser, run_command
from ragdemo.files import REPO_ROOT, parse_json, sha256, write_atomic
from ragdemo.ingest.parse import PROCESSED_DIR, count_words
from ragdemo.ingest.raw import (
    RAW_DIR,
    REGIONS,
    RawStoreError,
    Region,
    SavedPage,
    load_page,
    meta_path,
)
from ragdemo.ingest.topics import TOPICS_CSV, Topic, load_topics

logger = logging.getLogger(__name__)

MANIFEST_CSV = REPO_ROOT / "data" / "manifest.csv"
PARSER = command_parser("ragdemo.ingest.manifest")
USAGE = PARSER.format_usage().strip()
COLUMNS = (
    "slug",
    "url",
    "region",
    "title",
    "words",
    "fetched_at",
    "raw_sha256",
    "processed_sha256",
)
# The keys of a processed file that must agree with the `.meta.json` file.
META_KEYS = ("url", "region", "fetched_at")


class ManifestError(Exception):
    """The manifest cannot be written. The text gives the file or page and the
    cause."""


@dataclass(frozen=True)
class Row:
    """One page of the manifest, with its section count for the statistics."""

    slug: str
    url: str
    region: Region
    title: str
    words: int
    fetched_at: str
    raw_sha256: str
    processed_sha256: str
    sections: int


def run(
    *,
    raw_dir: Path = RAW_DIR,
    processed_dir: Path = PROCESSED_DIR,
    topics_path: Path = TOPICS_CSV,
    manifest_path: Path = MANIFEST_CSV,
) -> dict[str, int]:
    """Check all inputs, log the statistics, then write the manifest. Return the
    number of pages for each region."""
    topics = load_topics(topics_path, "manifest: data/topics.csv", ManifestError)
    rows: list[Row] = []
    for region in REGIONS:
        rows.extend(_region_rows(raw_dir, processed_dir, region))
    _check_topic_urls(topics, rows)
    _log_statistics(topics, rows)

    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(COLUMNS)
    for row in rows:
        writer.writerow(getattr(row, column) for column in COLUMNS)
    write_atomic(manifest_path, out.getvalue().encode("utf-8"))

    summary = {region: sum(r.region == region for r in rows) for region in REGIONS}
    logger.info("manifest: done: %d pages", len(rows))
    return summary


def _region_rows(raw_dir: Path, processed_dir: Path, region: Region) -> list[Row]:
    """The rows of one region, sorted by slug."""
    folder = raw_dir / region
    slugs = sorted(
        m.name.removesuffix(".meta.json") for m in folder.glob("*.meta.json")
    )
    if not slugs:
        raise ManifestError(f"manifest: data/raw/{region}: no .meta.json files")
    for processed in sorted((processed_dir / region).glob("*.json")):
        if processed.stem not in slugs:
            raise ManifestError(
                f"manifest: data/processed/{region}/{processed.name}: no raw page "
                f"with this slug"
            )
    rows = []
    for slug in slugs:
        try:
            page = load_page(folder, slug)
        except RawStoreError as cause:
            raise ManifestError(f"manifest: {region}/{slug}: {cause}") from cause
        raw_bytes = meta_path(folder, slug).read_bytes()
        processed_path = processed_dir / region / f"{slug}.json"
        label = f"data/processed/{region}/{slug}.json"
        if not processed_path.is_file():
            raise ManifestError(
                f"manifest: {region}/{slug}: no processed file {label} (run the parser)"
            )
        processed_bytes = processed_path.read_bytes()
        title, sections, words = _read_processed(processed_bytes, label, page)
        rows.append(
            Row(
                slug=slug,
                url=page.url,
                region=region,
                title=title,
                words=words,
                fetched_at=page.fetched_at,
                raw_sha256=sha256(raw_bytes),
                processed_sha256=sha256(processed_bytes),
                sections=sections,
            )
        )
    return rows


def _read_processed(data: bytes, label: str, page: SavedPage) -> tuple[str, int, int]:
    """The title, the section count and the word count of a processed file.

    A value of an unexpected form (for example a section with no `text`) raises
    `ManifestError` with the cause.
    """
    context = f"manifest: {label}"
    processed = parse_json(data, context, ManifestError)
    try:
        return _check_processed(processed, context, page)
    except (KeyError, TypeError, AttributeError) as cause:
        raise ManifestError(
            f"{context}: unexpected form ({type(cause).__name__}: {cause})"
        ) from cause


def _check_processed(
    processed: Any, context: str, page: SavedPage
) -> tuple[str, int, int]:
    if not isinstance(processed, dict):
        raise ManifestError(f"{context}: not a JSON object")
    if not isinstance(processed.get("title"), str):
        raise ManifestError(f"{context}: no 'title'")
    sections = processed.get("sections")
    if not isinstance(sections, list):
        raise ManifestError(f"{context}: no list 'sections'")
    for key in META_KEYS:
        if processed.get(key) != getattr(page, key):
            raise ManifestError(
                f"{context}: '{key}' is {processed.get(key)!r}, the .meta.json file "
                f"has {getattr(page, key)!r}"
            )
    words = count_words(sections)
    return processed["title"], len(sections), words


def _check_topic_urls(topics: list[Topic], rows: list[Row]) -> None:
    """Each URL of the topic list has a page of its region, and each page has its
    URL in the topic list."""
    for region in REGIONS:
        pages = {row.url for row in rows if row.region == region}
        listed = set()
        for topic in topics:
            for url in topic.urls[region]:
                if url not in pages:
                    raise ManifestError(
                        f"manifest: data/topics.csv: topic {topic.name}: {region} "
                        f"URL {url!r} has no page"
                    )
                listed.add(url)
        for row in rows:
            if row.region == region and row.url not in listed:
                raise ManifestError(
                    f"manifest: {region}/{row.slug}: the URL {row.url} is not in "
                    f"data/topics.csv"
                )


def _log_statistics(topics: list[Topic], rows: list[Row]) -> None:
    """Log the pages, sections and words of each region, of the total, and of each
    topic (D-new-corpus-03)."""
    for region in REGIONS:
        _log_counts(region, [row for row in rows if row.region == region])
    _log_counts("total", rows)
    for topic in topics:
        # A page counts once in each topic that lists its URL, in its own region.
        words = {
            region: sum(
                row.words
                for row in rows
                if row.region == region and row.url in set(topic.urls[region])
            )
            for region in REGIONS
        }
        logger.info(
            "manifest: topic %s: GB %d words, NI %d words",
            topic.name,
            words["GB"],
            words["NI"],
        )


def _log_counts(name: str, rows: list[Row]) -> None:
    logger.info(
        "manifest: %s: %d pages, %d sections, %d words",
        name,
        len(rows),
        sum(row.sections for row in rows),
        sum(row.words for row in rows),
    )


def main(arguments: list[str], **run_options: Any) -> int:
    return run_command(
        arguments, PARSER, lambda parsed: run(**run_options), ManifestError, logger
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
