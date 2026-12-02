"""The topic list `data/topics.csv`: one row for each topic, with its GB and NI URLs
and the difference between the two regions.

The fetcher, the manifest writer and the question validator read it with
`load_topics`. The contract is in
ARCHITECTURE.md §2.5.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from ragdemo.files import REPO_ROOT
from ragdemo.ingest.raw import Region

TOPICS_CSV = REPO_ROOT / "data" / "topics.csv"
# The URL column of each region. A cell with more than one URL uses `;` between the
# URLs (D-new-topics-01).
COLUMNS: dict[Region, str] = {"GB": "gb_urls", "NI": "ni_urls"}


@dataclass(frozen=True)
class Topic:
    name: str
    urls: dict[Region, tuple[str, ...]]
    # "same", or the NI rule and then the GB rule (D-new-topics-02).
    difference: str


def load_topics(path: Path, context: str, error: type[Exception]) -> list[Topic]:
    """The topics of `path`, in file order.

    A missing file or a missing `topic`, `gb_urls`, `ni_urls` or `difference` column
    raises `error("<context>: <cause>")`. The caller checks the URLs.
    """
    if not path.is_file():
        raise error(f"{context}: file not found ({path})")
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        columns = ["topic", *COLUMNS.values(), "difference"]
        missing = [c for c in columns if c not in (reader.fieldnames or [])]
    if missing:
        raise error(f"{context}: column not found: {', '.join(missing)}")
    return [
        Topic(
            row["topic"],
            {
                region: tuple(row[column].split(";"))
                for region, column in COLUMNS.items()
            },
            row["difference"],
        )
        for row in rows
    ]
