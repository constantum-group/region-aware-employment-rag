"""Parse the raw pages of `data/raw/` into `data/processed/{GB,NI}/<slug>.json`.

Usage: uv run --locked python -m ragdemo.ingest.parse

The contract is in ARCHITECTURE.md §2.4. The raw page store (`raw.py`) gives each
page with its checked files. The parser keeps only the main content, splits it into
sections at the h2 and h3 headings, checks the licence and writes one JSON file for
each page. The first error stops the run with a `ParseError` that names the page and
the cause.
"""

from __future__ import annotations

import json
import logging
import re
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, NamedTuple

from ragdemo.command import command_parser, run_command
from ragdemo.files import REPO_ROOT, parse_json, write_atomic
from ragdemo.ingest.raw import (
    RAW_DIR,
    REGIONS,
    RawStoreError,
    Region,
    SavedPage,
    load_page,
)

logger = logging.getLogger(__name__)

PROCESSED_DIR = REPO_ROOT / "data" / "processed"
PARSER = command_parser("ragdemo.ingest.parse")
USAGE = PARSER.format_usage().strip()

# Both sites publish their pages under the Open Government Licence v3.0 (RAG 2.5).
LICENCE = "OGL-UK-3.0"
# A page with one of these words in its main content can hold third-party material.
COPYRIGHT_MARKER = re.compile(r"©|\bcopyright\b", re.IGNORECASE)
# The divisions of the GB bank holiday calendar (D-new-parser-03). No NI dates for GB.
CALENDAR_DIVISIONS = {"england-and-wales": "England and Wales", "scotland": "Scotland"}
# The main content of an nidirect page.
NI_ARTICLE = re.compile(r'<article\b[^>]*\bid="main-article"[^>]*>')
NI_ARTICLE_END = "</article>"
# Site-wide parts inside the main content: share buttons, screen-reader labels,
# "For employers" links (nidirect), contact and address boxes (D-new-parser-04) and
# start buttons (GOV.UK).
DROP_CLASSES = frozenset(
    {
        "visually-hidden",
        "social-sharing",
        "page-footer-text",
        "contact",
        "address",
        "govuk-button",
    }
)
DROP_TAGS = frozenset(
    {"script", "style", "svg", "img", "picture", "noscript", "iframe", "form", "button"}
)
# The related-links sections at the end of nidirect pages (card RAG 2.4).
DROP_HEADINGS = frozenset({"More useful links", "Useful links"})
# The void elements of HTML: they have no end tag.
VOID_TAGS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "source",
        "track",
        "wbr",
    }
)
BLOCK_TAGS = frozenset(
    {
        "p",
        "div",
        "ul",
        "ol",
        "li",
        "table",
        "thead",
        "tbody",
        "tr",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "section",
        "article",
        "blockquote",
        "pre",
        "dl",
        "dt",
        "dd",
        "br",
    }
)
SECTION_HEADINGS = {"h2": 2, "h3": 3}
CELL_TAGS = ("td", "th")
# The anchor of a heading (D-new-parser-11): the rule of the GOV.UK heading ids.
# Lowercase; keep only a-z, 0-9, spaces and hyphens; remove the spaces at the start
# and the end; remove each character before the first letter; a space becomes a hyphen.
ANCHOR_DISALLOWED = re.compile(r"[^a-z0-9 -]")
ANCHOR_LEADING_NON_LETTERS = re.compile(r"^[^a-z]+")
# A paragraph or a line break inside a table cell.
CELL_LINE_BREAK = "; "


class ParseError(Exception):
    """A raw page or its content is wrong. The run stops."""


@dataclass
class Section:
    heading: str
    level: int
    url: str
    lines: list[str] = field(default_factory=list)
    # The `id` of the heading element on the page (GOV.UK `h2` and `h3`), or None.
    page_id: str | None = None

    def to_json(self, anchor: str) -> dict[str, Any]:
        return {
            "heading": self.heading,
            "level": self.level,
            "url": self.url,
            "anchor": anchor,
            "text": "\n".join(self.lines),
        }


class HtmlContent(NamedTuple):
    """The text of an HTML fragment: its h1 text (empty if none) and its sections."""

    title: str
    sections: list[Section]


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


class _Extractor(HTMLParser):
    """Collects the text of an HTML fragment as sections.

    The fragment starts in a level-1 section with the heading `heading` (empty for an
    nidirect page, which gets the text of its h1). Each h2 and h3 starts a new section.
    A list item starts with "- " or "N. ", a table row is "cell | cell".
    """

    def __init__(self, heading: str, url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.url = url
        self.title = ""
        self.sections = [Section(_clean(heading), 1, url)]
        self._parts: list[str] = []
        self._prefix = ""
        # The open elements of a dropped element, outermost first.
        self._dropped: list[str] = []
        self._heading_tag: str | None = None
        self._heading: list[str] = []
        self._heading_id: str | None = None
        self._lists: list[int | None] = []
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def _cell_text(self) -> str:
        return _clean("".join(self._cell or []))

    def _flush(self) -> None:
        text = _clean("".join(self._parts))
        self._parts = []
        if text:
            self.sections[-1].lines.append(self._prefix + text)
            self._prefix = ""

    def _is_dropped(self, tag: str, attrs: dict[str, str | None]) -> bool:
        classes = set((attrs.get("class") or "").split())
        return tag in DROP_TAGS or bool(classes & DROP_CLASSES)

    def handle_starttag(
        self, tag: str, attr_list: list[tuple[str, str | None]]
    ) -> None:
        if self._dropped or self._is_dropped(tag, dict(attr_list)):
            if tag not in VOID_TAGS:
                self._dropped.append(tag)
            return
        if tag in BLOCK_TAGS:
            if self._cell is not None and self._cell_text():
                self._cell = [self._cell_text(), CELL_LINE_BREAK]
            self._flush()
        if tag == "h1" or tag in SECTION_HEADINGS:
            self._heading_tag = tag
            self._heading = []
            self._heading_id = dict(attr_list).get("id")
        elif tag == "ul":
            self._lists.append(None)
        elif tag == "ol":
            self._lists.append(0)
        elif tag == "li":
            self._start_list_item()
        elif tag == "tr":
            self._row = []
        elif tag in CELL_TAGS and self._row is not None:
            self._cell = []

    def _start_list_item(self) -> None:
        number = self._lists[-1] if self._lists else None
        if number is None:
            self._prefix = "- "
        else:
            self._lists[-1] = number + 1
            self._prefix = f"{number + 1}. "

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID_TAGS:
            return
        if self._dropped:
            # An end tag closes its element and each element inside it that has no
            # end tag (for example an unclosed <p>), as a browser does.
            if tag in self._dropped:
                innermost = len(self._dropped) - 1 - self._dropped[::-1].index(tag)
                del self._dropped[innermost:]
            return
        if tag == self._heading_tag:
            self._end_heading(tag)
            return
        if tag in CELL_TAGS and self._cell is not None and self._row is not None:
            self._row.append(self._cell_text().rstrip(CELL_LINE_BREAK.strip()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            line = " | ".join(cell for cell in self._row if cell)
            if line:
                self.sections[-1].lines.append(line)
            self._row = None
        elif tag in ("ul", "ol") and self._lists:
            self._lists.pop()
        if tag in BLOCK_TAGS:
            self._flush()

    def _end_heading(self, tag: str) -> None:
        text = _clean("".join(self._heading))
        self._heading_tag = None
        if tag == "h1":
            self.title = text
            if not self.sections[0].heading:
                self.sections[0].heading = text
        else:
            self.sections.append(
                Section(text, SECTION_HEADINGS[tag], self.url, page_id=self._heading_id)
            )

    def handle_data(self, data: str) -> None:
        if self._dropped:
            return
        if self._heading_tag is not None:
            self._heading.append(data)
        elif self._cell is not None:
            self._cell.append(data)
        else:
            self._parts.append(data)

    def finish(self) -> HtmlContent:
        self.close()
        if self._dropped:
            raise ParseError(
                f"parse: {self.url}: a removed <{self._dropped[0]}> element has no "
                "end tag, so the rest of the page would be lost"
            )
        self._flush()
        sections = [s for s in self.sections if s.heading not in DROP_HEADINGS]
        return HtmlContent(self.title, sections)


def html_content(fragment: str, heading: str, url: str) -> HtmlContent:
    """The h1 text and the sections of an HTML fragment."""
    extractor = _Extractor(heading, url)
    extractor.feed(fragment)
    return extractor.finish()


def _saved_file(page: SavedPage, name: str) -> bytes:
    """The bytes of the raw file `name` of the page."""
    if name not in page.files:
        raise ParseError(f"parse: {page.region}/{page.slug}: no raw file '{name}'")
    return page.files[name]


def _read_json_file(page: SavedPage, name: str) -> Any:
    return parse_json(
        _saved_file(page, name), f"parse: {page.region}/{name}", ParseError
    )


def calendar_sections(page: SavedPage) -> list[Section]:
    """One section for each GB division of the bank holiday calendar."""
    name = f"{page.slug}.calendar.json"
    calendar = _read_json_file(page, name)
    sections = []
    for division, heading in CALENDAR_DIVISIONS.items():
        if not isinstance(calendar, dict) or division not in calendar:
            raise ParseError(f"parse: {page.region}/{name}: no division '{division}'")
        lines = []
        for event in calendar[division]["events"]:
            line = f"{event['date']}: {event['title']}"
            if event.get("notes"):
                line += f" ({event['notes']})"
            lines.append(line)
        sections.append(Section(heading, 2, page.url, lines))
    return sections


def parse_gb(page: SavedPage) -> HtmlContent:
    """Title and sections of a GOV.UK Content API page."""
    name = f"{page.slug}.json"
    content = _read_json_file(page, name)
    if not isinstance(content, dict) or not content.get("title"):
        raise ParseError(f"parse: {page.region}/{name}: no 'title'")
    title = content["title"]
    if content.get("schema_name") == "calendar":
        return HtmlContent(title, calendar_sections(page))
    details = content.get("details") or {}
    if details.get("parts"):
        sections = []
        for index, part in enumerate(details["parts"]):
            # The first part of a guide is at the guide URL (D-new-parser-02).
            url = page.url if index == 0 else f"{page.url}/{part['slug']}"
            sections += html_content(part["body"], part["title"], url).sections
        return HtmlContent(title, sections)
    if details.get("body"):
        return HtmlContent(
            title, html_content(details["body"], title, page.url).sections
        )
    raise ParseError(
        f"parse: {page.region}/{name}: no 'details.body' and no 'details.parts'"
    )


def parse_ni(page: SavedPage) -> HtmlContent:
    """Title and sections of the main content of an nidirect page."""
    name = f"{page.slug}.html"
    html = _saved_file(page, name).decode("utf-8")
    starts = list(NI_ARTICLE.finditer(html))
    if len(starts) != 1:
        raise ParseError(
            f"parse: {page.region}/{name}: {len(starts)} main articles "
            '(<article id="main-article">)'
        )
    end = html.find(NI_ARTICLE_END, starts[0].end())
    if end < 0:
        raise ParseError(f"parse: {page.region}/{name}: the main article has no end")
    content = html_content(html[starts[0].end() : end], "", page.url)
    if not content.title:
        raise ParseError(f"parse: {page.region}/{name}: the main article has no h1")
    return content


PARSERS: dict[Region, Callable[[SavedPage], HtmlContent]] = {
    "GB": parse_gb,
    "NI": parse_ni,
}


def check_licence(page: SavedPage, sections: list[Section]) -> str:
    """Return the licence of a page, or stop when its content has a copyright notice."""
    for section in sections:
        for text in (section.heading, *section.lines):
            if COPYRIGHT_MARKER.search(text):
                raise ParseError(
                    f"parse: {page.region}/{page.slug}: a copyright notice in the "
                    f"content ({text!r}): check the licence of the page (RAG 2.5)"
                )
    return LICENCE


def heading_anchor(heading: str) -> str:
    """The anchor of a heading, by the rule of the GOV.UK heading ids."""
    text = ANCHOR_DISALLOWED.sub("", heading.lower()).strip()
    return ANCHOR_LEADING_NON_LETTERS.sub("", text).replace(" ", "-")


def section_anchors(page: SavedPage, sections: list[Section]) -> list[str]:
    """The anchor of each section (D-new-parser-11), unique for each section URL.

    The second section with the same anchor and URL gets `-1`, the third `-2`. When
    the heading has an `id` on the page, the anchor must be equal to it.
    """
    counts: Counter[tuple[str, str]] = Counter()
    used: set[tuple[str, str]] = set()
    anchors = []
    for section in sections:
        anchor = heading_anchor(section.heading)
        if not anchor:
            raise ParseError(
                f"parse: {page.region}/{page.slug}: the heading {section.heading!r} "
                "gives no anchor"
            )
        repeat = counts[(section.url, anchor)]
        counts[(section.url, anchor)] += 1
        if repeat:
            anchor = f"{anchor}-{repeat}"
        if section.page_id is not None and anchor != section.page_id:
            raise ParseError(
                f"parse: {page.region}/{page.slug}: the anchor {anchor!r} of the "
                f"heading {section.heading!r} is not its page id {section.page_id!r}"
            )
        if (section.url, anchor) in used:
            raise ParseError(
                f"parse: {page.region}/{page.slug}: two sections of {section.url} "
                f"have the anchor {anchor!r}"
            )
        used.add((section.url, anchor))
        anchors.append(anchor)
    return anchors


def parse_page(page: SavedPage) -> dict[str, Any]:
    """The processed JSON object of one page (ARCHITECTURE.md §3)."""
    title, sections = PARSERS[page.region](page)
    if not any(section.lines for section in sections):
        raise ParseError(f"parse: {page.region}/{page.slug}: no text in the content")
    return {
        "url": page.url,
        "title": title,
        "region": page.region,
        "fetched_at": page.fetched_at,
        "licence": check_licence(page, sections),
        "sections": [
            section.to_json(anchor)
            for section, anchor in zip(sections, section_anchors(page, sections))
        ],
    }


def _load(folder: Path, region: Region, slug: str) -> SavedPage:
    try:
        return load_page(folder, slug)
    except RawStoreError as problem:
        raise ParseError(f"parse: {region}/{slug}: {problem}") from problem


def _parse(page: SavedPage) -> dict[str, Any]:
    try:
        return parse_page(page)
    except (KeyError, TypeError, UnicodeDecodeError) as problem:
        raise ParseError(
            f"parse: {page.region}/{page.slug}: the raw file has an unexpected form, "
            f"or the parser has a bug ({type(problem).__name__}: {problem})"
        ) from problem


def count_words(sections: list[dict[str, Any]]) -> int:
    """The number of words of the section texts (the text split at white space).

    The parser log and the corpus manifest (ARCHITECTURE.md §2.6) use this count.
    """
    return sum(len(section["text"].split()) for section in sections)


def run(
    *, raw_dir: Path = RAW_DIR, processed_dir: Path = PROCESSED_DIR
) -> dict[str, int]:
    """Parse each raw page. Return the number of pages for each region."""
    summary = {}
    for region in REGIONS:
        folder = raw_dir / region
        slugs = sorted(
            m.name.removesuffix(".meta.json") for m in folder.glob("*.meta.json")
        )
        if not slugs:
            raise ParseError(f"parse: data/raw/{region}: no .meta.json files")
        out_dir = processed_dir / region
        out_dir.mkdir(parents=True, exist_ok=True)
        for old in sorted(out_dir.glob("*.json")):
            if old.stem not in slugs:
                raise ParseError(
                    f"parse: data/processed/{region}/{old.name}: no raw page "
                    f"with this slug; delete the file"
                )
        for slug in slugs:
            processed = _parse(_load(folder, region, slug))
            text = json.dumps(processed, ensure_ascii=False, indent=2) + "\n"
            write_atomic(out_dir / f"{slug}.json", text.encode("utf-8"))
            words = count_words(processed["sections"])
            logger.info(
                "parse: %s/%s: %d sections, %d words",
                region,
                slug,
                len(processed["sections"]),
                words,
            )
        summary[region] = len(slugs)
    logger.info("parse: done: %d GB pages, %d NI pages", summary["GB"], summary["NI"])
    return summary


def main(arguments: list[str], **run_options: Any) -> int:
    return run_command(
        arguments, PARSER, lambda parsed: run(**run_options), ParseError, logger
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
