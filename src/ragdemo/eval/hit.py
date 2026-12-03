"""Retrieval hit metric: are the gold sources in the passages that the answer
model got? Card RAG 5.4. The contract is in ARCHITECTURE.md §2.17 (made as an
isolated component, RULES.md §6, D-new-metrics-01). No API call.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

_WHITE_SPACE = re.compile(r"\s+")


class HitError(Exception):
    """A wrong input of the hit metric. The text gives the module and the cause."""


@dataclass(frozen=True)
class Source:
    """One source of an `answer()` result (ARCHITECTURE.md §2.2)."""

    url: str
    section: str
    text: str


@dataclass(frozen=True)
class GoldSection:
    """One gold source of a question: its id, the URL of its page and its text."""

    source: str
    page_url: str
    text: str


@dataclass(frozen=True)
class HitScore:
    """The hit results of one answerable question."""

    page_hit: bool
    section_hit: bool
    all_pages: bool
    all_sections: bool
    source_count: int


def _normal(text: str) -> str:
    return _WHITE_SPACE.sub(" ", text).strip()


def on_page(url: str, page_url: str) -> bool:
    """True when `url` is the page `page_url` or a guide part of it (§2.17)."""
    return url == page_url or url.startswith(page_url + "/")


def page_match(source: Source, gold: GoldSection) -> bool:
    """True when the source URL is the gold page or a guide part of it."""
    return on_page(source.url, gold.page_url)


def section_match(source: Source, gold: GoldSection, min_chars: int) -> bool:
    """True when the source is on the gold page and its text holds a span of the
    gold section text of at least min(min_chars, length of the section) characters."""
    if not page_match(source, gold):
        return False
    section = _normal(gold.text)
    text = _normal(source.text)
    span = min(min_chars, len(section))
    return any(
        section[start : start + span] in text
        for start in range(len(section) - span + 1)
    )


def score(
    sources: Sequence[Source], gold: Sequence[GoldSection], min_chars: int
) -> HitScore:
    """The hit results of one answerable question (ARCHITECTURE.md §2.17)."""
    if not gold:
        raise HitError("hit: the question has no gold source (unanswerable)")
    if isinstance(min_chars, bool) or not isinstance(min_chars, int) or min_chars < 1:
        raise HitError(f"hit: min_chars must be a positive integer, not {min_chars!r}")
    for item in gold:
        if not item.page_url:
            raise HitError(f"hit: {item.source}: the page URL is empty")
        if not _normal(item.text):
            raise HitError(f"hit: {item.source}: the section text is empty")

    pages = [any(page_match(s, g) for s in sources) for g in gold]
    sections = [any(section_match(s, g, min_chars) for s in sources) for g in gold]
    return HitScore(
        page_hit=any(pages),
        section_hit=any(sections),
        all_pages=all(pages),
        all_sections=all(sections),
        source_count=len(sources),
    )
