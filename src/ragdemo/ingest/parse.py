"""Parse the raw pages of `data/raw/` into `data/processed/{GB,NI}/<slug>.json`.

Usage: uv run --locked python -m ragdemo.ingest.parse

The contract is in ARCHITECTURE.md §2.4. Each page in `data/raw/<region>/` has a
`<slug>.meta.json` file from the fetcher. The parser checks the `sha256` of each raw
file, keeps only the main content, splits it into sections at the h2 and h3 headings,
checks the licence and writes one JSON file for each page. The first error stops the
run with a `ParseError` that names the file and the cause.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import sys
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "raw"
PROCESSED_DIR = REPO_ROOT / "data" / "processed"
USAGE = "usage: uv run --locked python -m ragdemo.ingest.parse"
USAGE_EXIT_CODE = 2
ERROR_EXIT_CODE = 1

REGIONS = ("GB", "NI")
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
# "For employers" links (nidirect), contact and address boxes and start buttons (GOV.UK).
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
# The related-links block that nidirect adds after the text of each page.
DROP_HEADINGS = frozenset({"More useful links"})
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
    }
)
SECTION_HEADINGS = {"h2": 2, "h3": 3}
# A paragraph or a line break inside a table cell.
CELL_LINE_BREAK = "; "


class ParseError(Exception):
    """A raw file, a `.meta.json` file or a page is wrong. The run stops."""


@dataclass
class Section:
    heading: str
    level: int
    url: str
    lines: list[str] = field(default_factory=list)

    def to_json(self) -> dict[str, Any]:
        return {
            "heading": self.heading,
            "level": self.level,
            "url": self.url,
            "text": "\n".join(self.lines),
        }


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
        self._skip = 0
        self._heading_tag: str | None = None
        self._heading: list[str] = []
        self._lists: list[int | None] = []
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def _flush(self) -> None:
        text = _clean("".join(self._parts))
        self._parts = []
        if text:
            self.sections[-1].lines.append(self._prefix + text)
            self._prefix = ""

    def _dropped(self, tag: str, attrs: dict[str, str | None]) -> bool:
        classes = set((attrs.get("class") or "").split())
        return tag in DROP_TAGS or bool(classes & DROP_CLASSES)

    def handle_starttag(
        self, tag: str, attr_list: list[tuple[str, str | None]]
    ) -> None:
        if self._skip:
            if tag not in VOID_TAGS:
                self._skip += 1
            return
        if self._dropped(tag, dict(attr_list)):
            if tag not in VOID_TAGS:
                self._skip = 1
            return
        if tag in BLOCK_TAGS or tag == "br":
            if self._cell is not None and _clean("".join(self._cell)):
                self._cell = [_clean("".join(self._cell)), CELL_LINE_BREAK]
            self._flush()
        if tag in ("h1", *SECTION_HEADINGS):
            self._heading_tag = tag
            self._heading = []
        elif tag == "ul":
            self._lists.append(None)
        elif tag == "ol":
            self._lists.append(0)
        elif tag == "li":
            number = self._lists[-1] if self._lists else None
            if number is None:
                self._prefix = "- "
            else:
                self._lists[-1] = number + 1
                self._prefix = f"{number + 1}. "
        elif tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID_TAGS:
            return
        if self._skip:
            self._skip -= 1
            return
        if tag == self._heading_tag:
            text = _clean("".join(self._heading))
            self._heading_tag = None
            if tag == "h1":
                self.title = text
                if not self.sections[0].heading:
                    self.sections[0].heading = text
            else:
                self.sections.append(Section(text, SECTION_HEADINGS[tag], self.url))
            return
        if tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append(
                _clean("".join(self._cell)).rstrip(CELL_LINE_BREAK.strip())
            )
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

    def handle_data(self, data: str) -> None:
        if self._skip:
            return
        if self._heading_tag is not None:
            self._heading.append(data)
        elif self._cell is not None:
            self._cell.append(data)
        else:
            self._parts.append(data)

    def finish(self) -> list[Section]:
        self.close()
        self._flush()
        return [s for s in self.sections if s.heading not in DROP_HEADINGS]


def html_sections(fragment: str, heading: str, url: str) -> tuple[str, list[Section]]:
    """Return the h1 text (empty if none) and the sections of an HTML fragment."""
    extractor = _Extractor(heading, url)
    extractor.feed(fragment)
    sections = extractor.finish()
    return extractor.title, sections


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_json(path: Path, data: bytes) -> Any:
    try:
        return json.loads(data)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ParseError(f"parse: {path.name}: not valid JSON ({error})") from error


@dataclass(frozen=True)
class RawPage:
    region: str
    slug: str
    url: str
    fetched_at: str
    files: dict[str, bytes]


def read_raw_page(meta_path: Path, region: str) -> RawPage:
    """Read a `.meta.json` file and its raw files. Check each `sha256`."""
    meta = _read_json(meta_path, meta_path.read_bytes())
    slug = meta_path.name.removesuffix(".meta.json")
    if not isinstance(meta, dict):
        raise ParseError(f"parse: {meta_path.name}: not a JSON object")
    for key in ("url", "region", "slug", "fetched_at", "files"):
        if key not in meta:
            raise ParseError(f"parse: {meta_path.name}: no '{key}'")
    if meta["region"] != region or meta["slug"] != slug:
        raise ParseError(
            f"parse: {meta_path.name}: region {meta['region']} and slug "
            f"{meta['slug']} do not agree with data/raw/{region}/{slug}"
        )
    files = {}
    for entry in meta["files"]:
        path = meta_path.parent / entry["name"]
        if not path.is_file():
            raise ParseError(f"parse: {path.name}: the file is missing")
        data = path.read_bytes()
        if _sha256(data) != entry["sha256"]:
            raise ParseError(
                f"parse: {path.name}: the sha256 does not agree with {meta_path.name}"
            )
        files[entry["name"]] = data
    return RawPage(region, slug, meta["url"], meta["fetched_at"], files)


def _file(page: RawPage, name: str) -> tuple[Path, bytes]:
    if name not in page.files:
        raise ParseError(f"parse: {page.slug}.meta.json: no file '{name}'")
    return Path(name), page.files[name]


def calendar_sections(page: RawPage) -> list[Section]:
    """One section for each GB division of the bank holiday calendar."""
    path, data = _file(page, f"{page.slug}.calendar.json")
    calendar = _read_json(path, data)
    sections = []
    for division, heading in CALENDAR_DIVISIONS.items():
        if not isinstance(calendar, dict) or division not in calendar:
            raise ParseError(f"parse: {path}: no division '{division}'")
        lines = []
        for event in calendar[division]["events"]:
            line = f"{event['date']}: {event['title']}"
            if event.get("notes"):
                line += f" ({event['notes']})"
            lines.append(line)
        sections.append(Section(heading, 2, page.url, lines))
    return sections


def parse_gb(page: RawPage) -> tuple[str, list[Section]]:
    """Title and sections of a GOV.UK Content API page."""
    path, data = _file(page, f"{page.slug}.json")
    content = _read_json(path, data)
    if not isinstance(content, dict) or not content.get("title"):
        raise ParseError(f"parse: {path}: no 'title'")
    title = content["title"]
    if content.get("schema_name") == "calendar":
        return title, calendar_sections(page)
    details = content.get("details") or {}
    if details.get("parts"):
        sections = []
        for index, part in enumerate(details["parts"]):
            # The first part of a guide is at the guide URL (D-new-parser-02).
            url = page.url if index == 0 else f"{page.url}/{part['slug']}"
            sections += html_sections(part["body"], part["title"], url)[1]
        return title, sections
    if details.get("body"):
        return title, html_sections(details["body"], title, page.url)[1]
    raise ParseError(f"parse: {path}: no 'details.body' and no 'details.parts'")


def parse_ni(page: RawPage) -> tuple[str, list[Section]]:
    """Title and sections of the main content of an nidirect page."""
    path, data = _file(page, f"{page.slug}.html")
    html = data.decode("utf-8")
    starts = list(NI_ARTICLE.finditer(html))
    if len(starts) != 1:
        raise ParseError(
            f'parse: {path}: {len(starts)} main articles (<article id="main-article">)'
        )
    end = html.find(NI_ARTICLE_END, starts[0].end())
    if end < 0:
        raise ParseError(f"parse: {path}: the main article has no end")
    title, sections = html_sections(html[starts[0].end() : end], "", page.url)
    if not title:
        raise ParseError(f"parse: {path}: the main article has no h1 title")
    return title, sections


def check_licence(page: RawPage, sections: list[Section]) -> str:
    """Return the licence of a page, or stop when its content has a copyright notice."""
    for section in sections:
        for text in (section.heading, *section.lines):
            if COPYRIGHT_MARKER.search(text):
                raise ParseError(
                    f"parse: {page.region}/{page.slug}: a copyright notice in the "
                    f"content ({text!r}): check the licence of the page (RAG 2.5)"
                )
    return LICENCE


def parse_page(page: RawPage) -> dict[str, Any]:
    """The processed JSON object of one page (ARCHITECTURE.md §3)."""
    title, sections = parse_gb(page) if page.region == "GB" else parse_ni(page)
    if not any(section.lines for section in sections):
        raise ParseError(f"parse: {page.region}/{page.slug}: no text in the content")
    return {
        "url": page.url,
        "title": title,
        "region": page.region,
        "fetched_at": page.fetched_at,
        "licence": check_licence(page, sections),
        "sections": [section.to_json() for section in sections],
    }


def _write_atomic(path: Path, text: str) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8", newline="\n")
    os.replace(temporary, path)


def run(
    *, raw_dir: Path = RAW_DIR, processed_dir: Path = PROCESSED_DIR
) -> dict[str, int]:
    """Parse each raw page. Return the number of pages for each region."""
    summary = {}
    for region in REGIONS:
        metas = sorted((raw_dir / region).glob("*.meta.json"))
        if not metas:
            raise ParseError(f"parse: data/raw/{region}: no .meta.json files")
        slugs = {meta.name.removesuffix(".meta.json") for meta in metas}
        out_dir = processed_dir / region
        out_dir.mkdir(parents=True, exist_ok=True)
        for old in sorted(out_dir.glob("*.json")):
            if old.stem not in slugs:
                raise ParseError(
                    f"parse: data/processed/{region}/{old.name}: no raw page "
                    f"with this slug; delete the file"
                )
        for meta in metas:
            try:
                page = read_raw_page(meta, region)
                processed = parse_page(page)
            except (KeyError, TypeError, UnicodeDecodeError) as error:
                raise ParseError(
                    f"parse: {region}/{meta.name}: a raw file does not have the "
                    f"expected form ({type(error).__name__}: {error})"
                ) from error
            text = json.dumps(processed, ensure_ascii=False, indent=2) + "\n"
            _write_atomic(out_dir / f"{page.slug}.json", text)
            words = sum(len(s["text"].split()) for s in processed["sections"])
            logger.info(
                "parse: %s/%s: %d sections, %d words",
                region,
                page.slug,
                len(processed["sections"]),
                words,
            )
        summary[region] = len(metas)
    logger.info("parse: done: %d GB pages, %d NI pages", summary["GB"], summary["NI"])
    return summary


def main(arguments: list[str], **run_options: Any) -> int:
    if arguments:
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT_CODE
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        run(**run_options)
    except ParseError as error:
        logger.error("%s", error)
        return ERROR_EXIT_CODE
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
