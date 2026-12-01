import hashlib
import json
import logging

import pytest

from ragdemo.ingest.parse import LICENCE, ParseError, main, run

GB_URL = "https://www.gov.uk/example-guide"
GB_ANSWER_URL = "https://www.gov.uk/example-answer"
CAL_URL = "https://www.gov.uk/bank-holidays"
NI_URL = "https://www.nidirect.gov.uk/articles/example-page"
FETCHED_AT = "2026-11-29T15:00:00Z"

# Hand-made samples with the structure of the real pages (D-new-parser-01).
# The text is ours. No real site text, no contact details.
GUIDE = {
    "title": "Example guide",
    "schema_name": "guide",
    "details": {
        "parts": [
            {
                "title": "Overview",
                "slug": "overview",
                "body": (
                    "<p>Intro text of the guide.</p>\n"
                    '<h2 id="first-rule">First rule</h2>\n'
                    "<p>You get 2 weeks.</p>\n"
                    '<div role="note" class="application-notice info-notice">'
                    "<p>A note with a rule.</p></div>\n"
                ),
            },
            {
                "title": "Eligibility",
                "slug": "eligibility",
                "body": (
                    "<h2>Who can get it</h2>\n<p>You must:</p>\n"
                    "<ul>\n  <li>be an employee</li>\n  <li>give notice</li>\n</ul>\n"
                    "<h3>Agency workers</h3>\n<p>Other rules apply.</p>\n"
                ),
            },
        ]
    },
}
ANSWER = {
    "title": "Example answer",
    "schema_name": "answer",
    "details": {
        "body": (
            "<p>The rate&nbsp;depends   on your age.</p>\n"
            "<h2>Rates</h2>\n"
            "<table><thead><tr><th>Age</th><th>Rate</th></tr></thead>"
            "<tbody><tr><td>21 and over</td><td>£10</td></tr>"
            "<tr><td><p>Under 18</p><p>Apprentice</p></td><td>£5</td></tr></tbody>"
            "</table>\n"
            '<ol class="steps"><li>Ask your employer.</li><li>Get help.</li></ol>\n'
            '<div class="example"><p>Example</p><p>A worker aged 21 gets £10.</p></div>\n'
            '<div class="contact"><p>Example helpline<br>Telephone: 0000 000 0000</p></div>\n'
            '<div class="address"><div class="adr org fn"><p>Example office<br>'
            "PO Box 0</p></div></div>\n"
            '<p><a class="gem-c-button govuk-button govuk-button--start" href="/x">'
            'Start now<svg class="icon"><path d="M0"></path></svg></a></p>\n'
            '<p>Text after the button.<img src="x.png" alt="An image"></p>\n'
        )
    },
}
CALENDAR_PAGE = {"title": "UK bank holidays", "schema_name": "calendar", "details": {}}
CALENDAR = {
    "england-and-wales": {
        "division": "england-and-wales",
        "events": [
            {
                "title": "New Year’s Day",
                "date": "2026-01-01",
                "notes": "",
                "bunting": True,
            },
            {"title": "Boxing Day", "date": "2026-12-28", "notes": "Substitute day"},
        ],
    },
    "scotland": {
        "division": "scotland",
        "events": [{"title": "St Andrew’s Day", "date": "2026-11-30", "notes": ""}],
    },
    "northern-ireland": {
        "division": "northern-ireland",
        "events": [{"title": "Battle of the Boyne", "date": "2026-07-13", "notes": ""}],
    },
}
NI_HTML = """<!DOCTYPE html><html><head><title>Example page | nidirect</title>
<script>var tracking = 1;</script><style>.x{}</style></head><body>
<div id="cookie-banner"><p>SITE-COOKIE-BANNER text</p></div>
<nav class="main-menu"><h2 class="visually-hidden">Main navigation</h2>
<ul><li><a href="/">SITE-NAVIGATION link</a></li></ul></nav>
<main id="main-content">
  <article class="ga-main article-content" id="main-article">
    <h1 class="page-title">
      Example page</h1>
    <div class="page-summary" role="presentation"><p>Summary of the page.</p></div>
    <h2>Your rights</h2><p>You have a right to 1 week.</p><h4>A small heading</h4>
    <p>More text.</p><p class="info-notice">&nbsp;</p>
    <h3>Exceptions</h3><ul><li><a href="/articles/other">Other page</a></li></ul>
    <div class="page-footer-text" role="presentation"><h2>For employers</h2>
    <p>SITE-EMPLOYERS link</p></div>
    <h2>More useful links</h2>
    <ul><li><a href="/information">SITE-MORE-LINKS link</a></li></ul>
    <div id="block-originssocialsharing" class="container"><div class="social-sharing">
    <span class="social-sharing__label">SITE-SHARE label</span>
    <a class="facebook-share share-link"><span class="share-link__button">
    <svg><title>SITE-SVG-TITLE</title><path d="M0"></path></svg></span>
    <span class="visually-hidden">SITE-HIDDEN text</span></a></div></div>
  </article>
  <aside id="second_sidebar"><h2 class="menu-title">SITE-RELATED content</h2></aside>
</main>
<section id="section-feedback"><h2>SITE-FEEDBACK form</h2><form><input></form></section>
<footer id="footer"><h2>SITE-FOOTER links</h2><a href="/articles/crown-copyright">Crown
copyright</a></footer>
</body></html>
"""


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def save_raw(raw_dir, region, slug, url, files):
    """Write raw files and their `.meta.json` file, as the fetcher does."""
    folder = raw_dir / region
    folder.mkdir(parents=True, exist_ok=True)
    entries = []
    for name, data in files.items():
        (folder / name).write_bytes(data)
        entries.append({"name": name, "bytes": len(data), "sha256": _sha256(data)})
    meta = {
        "url": url,
        "region": region,
        "slug": slug,
        "fetched_at": FETCHED_AT,
        "attempts": 1,
        "files": entries,
    }
    (folder / f"{slug}.meta.json").write_text(json.dumps(meta), encoding="utf-8")


def _json(value):
    return json.dumps(value).encode()


def save_gb(raw_dir, slug="example-guide", url=GB_URL, content=GUIDE):
    save_raw(raw_dir, "GB", slug, url, {f"{slug}.json": _json(content)})


def save_ni(raw_dir, slug="example-page", url=NI_URL, html=NI_HTML):
    save_raw(raw_dir, "NI", slug, url, {f"{slug}.html": html.encode()})


def save_calendar(raw_dir, calendar=CALENDAR):
    save_raw(
        raw_dir,
        "GB",
        "bank-holidays",
        CAL_URL,
        {
            "bank-holidays.json": _json(CALENDAR_PAGE),
            "bank-holidays.calendar.json": _json(calendar),
        },
    )


@pytest.fixture
def dirs(tmp_path):
    return tmp_path / "raw", tmp_path / "processed"


def parse(dirs, region, slug):
    raw_dir, processed_dir = dirs
    if not (raw_dir / "NI").exists():
        save_ni(raw_dir, slug="other-page")
    if not (raw_dir / "GB").exists():
        save_gb(raw_dir, slug="other-guide")
    run(raw_dir=raw_dir, processed_dir=processed_dir)
    path = processed_dir / region / f"{slug}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def all_text(page):
    return "\n".join(s["heading"] + "\n" + s["text"] for s in page["sections"])


def test_gb_guide_parts_become_sections(dirs):
    """T-parse-01: Parser contract: GB guide; D-new-parser-02 (section URLs)."""
    save_gb(dirs[0])
    page = parse(dirs, "GB", "example-guide")
    assert {
        k: page[k] for k in ("url", "title", "region", "fetched_at", "licence")
    } == {
        "url": GB_URL,
        "title": "Example guide",
        "region": "GB",
        "fetched_at": FETCHED_AT,
        "licence": LICENCE,
    }
    assert page["sections"] == [
        {
            "heading": "Overview",
            "level": 1,
            "url": GB_URL,
            "text": "Intro text of the guide.",
        },
        {
            "heading": "First rule",
            "level": 2,
            "url": GB_URL,
            "text": "You get 2 weeks.\nA note with a rule.",
        },
        {
            "heading": "Eligibility",
            "level": 1,
            "url": f"{GB_URL}/eligibility",
            "text": "",
        },
        {
            "heading": "Who can get it",
            "level": 2,
            "url": f"{GB_URL}/eligibility",
            "text": "You must:\n- be an employee\n- give notice",
        },
        {
            "heading": "Agency workers",
            "level": 3,
            "url": f"{GB_URL}/eligibility",
            "text": "Other rules apply.",
        },
    ]


def test_gb_answer_page_text_format(dirs):
    """T-parse-02: Card RAG 2.4: lists and tables stay readable text; GB page with
    `details.body`."""
    save_gb(dirs[0], slug="example-answer", url=GB_ANSWER_URL, content=ANSWER)
    page = parse(dirs, "GB", "example-answer")
    first, rates = page["sections"]
    assert first == {
        "heading": "Example answer",
        "level": 1,
        "url": GB_ANSWER_URL,
        "text": "The rate depends on your age.",
    }
    assert rates["heading"] == "Rates"
    assert rates["text"].split("\n")[:6] == [
        "Age | Rate",
        "21 and over | £10",
        "Under 18; Apprentice | £5",
        "1. Ask your employer.",
        "2. Get help.",
        "Example",
    ]


def test_gb_drops_contact_boxes_buttons_and_images(dirs):
    """T-parse-03: Card RAG 2.4: drop logos and images; brief rule 6 and R-13: no
    contact details from the contact and address boxes; D-new-parser-04."""
    save_gb(dirs[0], slug="example-answer", url=GB_ANSWER_URL, content=ANSWER)
    text = all_text(parse(dirs, "GB", "example-answer"))
    for dropped in ("helpline", "Telephone", "0000", "PO Box", "Start now", "An image"):
        assert dropped not in text
    assert "A worker aged 21 gets £10." in text
    assert text.endswith("Text after the button.")


def test_ni_keeps_only_the_main_content(dirs):
    """T-parse-04: Card RAG 2.4: drop navigation, footers, cookie banners, related
    content, share buttons; known trap of handover 10 (nidirect site-wide text)."""
    save_ni(dirs[0])
    page = parse(dirs, "NI", "example-page")
    assert page["title"] == "Example page"
    assert page["region"] == "NI"
    assert page["licence"] == LICENCE
    assert [(s["heading"], s["level"], s["url"]) for s in page["sections"]] == [
        ("Example page", 1, NI_URL),
        ("Your rights", 2, NI_URL),
        ("Exceptions", 3, NI_URL),
    ]
    assert page["sections"][0]["text"] == "Summary of the page."
    assert page["sections"][1]["text"] == (
        "You have a right to 1 week.\nA small heading\nMore text."
    )
    assert page["sections"][2]["text"] == "- Other page"
    assert "SITE-" not in json.dumps(page)


def test_calendar_gives_gb_divisions_only(dirs):
    """T-parse-05: D-new-fetcher-02 and D-new-parser-03: GB bank holidays for England
    and Wales, and Scotland as its own section; no NI dates in the GB page."""
    save_calendar(dirs[0])
    page = parse(dirs, "GB", "bank-holidays")
    assert page["title"] == "UK bank holidays"
    assert page["sections"] == [
        {
            "heading": "England and Wales",
            "level": 2,
            "url": CAL_URL,
            "text": "2026-01-01: New Year’s Day\n2026-12-28: Boxing Day (Substitute day)",
        },
        {
            "heading": "Scotland",
            "level": 2,
            "url": CAL_URL,
            "text": "2026-11-30: St Andrew’s Day",
        },
    ]
    assert "Boyne" not in json.dumps(page)


def test_calendar_without_a_division_stops(dirs):
    """T-parse-06: Parser contract: a calendar file with no `scotland` division."""
    calendar = {k: v for k, v in CALENDAR.items() if k != "scotland"}
    save_calendar(dirs[0], calendar)
    save_ni(dirs[0])
    with pytest.raises(
        ParseError, match="parse: bank-holidays.calendar.json: .*scotland"
    ):
        run(raw_dir=dirs[0], processed_dir=dirs[1])


def _break_raw(raw_dir, change):
    save_gb(raw_dir)
    save_ni(raw_dir)
    change(raw_dir / "GB")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            lambda d: (d / "example-guide.json").write_text("{}"),
            "parse: example-guide.json: the sha256 does not agree",
        ),
        (
            lambda d: (d / "example-guide.json").unlink(),
            "parse: example-guide.json: the file is missing",
        ),
        (
            lambda d: (d / "example-guide.meta.json").write_text("not json"),
            "parse: example-guide.meta.json: not valid JSON",
        ),
        (
            lambda d: (d / "example-guide.meta.json").write_text(
                (d / "example-guide.meta.json").read_text().replace('"GB"', '"NI"')
            ),
            "parse: example-guide.meta.json: region NI and slug example-guide",
        ),
        (
            lambda d: (d / "example-guide.meta.json").write_text('{"url": "x"}'),
            "parse: example-guide.meta.json: no 'region'",
        ),
        (
            lambda d: (d / "example-guide.meta.json").write_text(
                (d / "example-guide.meta.json")
                .read_text()
                .replace('"sha256"', '"hash"')
            ),
            "parse: GB/example-guide.meta.json: a raw file does not have the expected form",
        ),
    ],
)
def test_raw_files_are_checked(dirs, change, message):
    """T-parse-07: Parser contract: each raw file agrees with its `.meta.json` file."""
    _break_raw(dirs[0], change)
    with pytest.raises(ParseError, match=message):
        run(raw_dir=dirs[0], processed_dir=dirs[1])


@pytest.mark.parametrize(
    ("region", "content", "message"),
    [
        ("GB", {"schema_name": "guide", "details": {}}, "no 'title'"),
        ("GB", {"title": "T", "details": {"parts": []}}, "no 'details.body' and no"),
        (
            "GB",
            {"title": "T", "details": {"body": "<p> </p>"}},
            "no text in the content",
        ),
        (
            "GB",
            {
                "title": "T",
                "details": {
                    "parts": [
                        {"title": "A", "slug": "a", "body": "<p>x</p>"},
                        {"title": "B", "body": "<p>y</p>"},
                    ]
                },
            },
            "a raw file does not have the expected form .*slug",
        ),
        ("NI", "<html><main><h1>T</h1><p>x</p></main></html>", "0 main articles"),
        (
            "NI",
            '<article id="main-article"><h1>T</h1></article>' * 2,
            "2 main articles",
        ),
        ("NI", '<article id="main-article"><h1>T</h1><p>x</p>', "has no end"),
        ("NI", '<article id="main-article"><p>x</p></article>', "no h1 title"),
    ],
)
def test_content_errors_stop_the_run(dirs, region, content, message):
    """T-parse-08: Parser contract: a page with no main content stops the run."""
    if region == "GB":
        save_gb(dirs[0], content=content)
        save_ni(dirs[0])
    else:
        save_ni(dirs[0], html=content)
        save_gb(dirs[0])
    with pytest.raises(ParseError, match=message):
        run(raw_dir=dirs[0], processed_dir=dirs[1])


@pytest.mark.parametrize("notice", ["© Example Ltd 2026", "Copyright of the author"])
def test_copyright_notice_stops_the_run(dirs, notice):
    """T-parse-09: Card RAG 2.5: a page marked as third-party content is not kept."""
    body = f"<p>Rules.</p><p>{notice}</p>"
    save_gb(dirs[0], content={"title": "T", "details": {"body": body}})
    save_ni(dirs[0])
    with pytest.raises(ParseError, match="parse: GB/example-guide: a copyright notice"):
        run(raw_dir=dirs[0], processed_dir=dirs[1])
    assert not (dirs[1] / "GB" / "example-guide.json").exists()


def test_output_files(dirs):
    """T-parse-10: Parser contract: one UTF-8 JSON file for each page, keys in the
    order of ARCHITECTURE.md §3; a second run gives the same bytes; no `.tmp` file."""
    raw_dir, processed_dir = dirs
    save_gb(raw_dir)
    save_calendar(raw_dir)
    save_ni(raw_dir)
    assert run(raw_dir=raw_dir, processed_dir=processed_dir) == {"GB": 2, "NI": 1}
    files = sorted(
        p.relative_to(processed_dir).as_posix() for p in processed_dir.rglob("*")
    )
    assert files == [
        "GB",
        "GB/bank-holidays.json",
        "GB/example-guide.json",
        "NI",
        "NI/example-page.json",
    ]
    first = (processed_dir / "GB" / "bank-holidays.json").read_bytes()
    page = json.loads(first.decode("utf-8"))
    assert list(page) == ["url", "title", "region", "fetched_at", "licence", "sections"]
    assert list(page["sections"][0]) == ["heading", "level", "url", "text"]
    assert "New Year’s Day".encode() in first
    run(raw_dir=raw_dir, processed_dir=processed_dir)
    assert (processed_dir / "GB" / "bank-holidays.json").read_bytes() == first


def test_old_processed_file_and_no_raw_pages_stop_the_run(dirs):
    """T-parse-11: Parser contract: a processed file with no raw page; a region with no
    raw pages."""
    raw_dir, processed_dir = dirs
    save_gb(raw_dir)
    with pytest.raises(ParseError, match=r"parse: data/raw/NI: no \.meta\.json files"):
        run(raw_dir=raw_dir, processed_dir=processed_dir)
    save_ni(raw_dir)
    (processed_dir / "NI").mkdir(parents=True)
    (processed_dir / "NI" / "removed-page.json").write_text("{}")
    with pytest.raises(ParseError, match="NI/removed-page.json: no raw page"):
        run(raw_dir=raw_dir, processed_dir=processed_dir)


def test_main_exit_codes_and_log(dirs, capsys, caplog):
    """T-parse-12: Parser contract: wrong argument (exit 2), error (exit 1), log."""
    raw_dir, processed_dir = dirs
    assert main(["--all"], raw_dir=raw_dir, processed_dir=processed_dir) == 2
    assert "usage:" in capsys.readouterr().err
    assert not processed_dir.exists()
    caplog.set_level(logging.INFO, logger="ragdemo.ingest.parse")
    assert main([], raw_dir=raw_dir, processed_dir=processed_dir) == 1
    assert "parse: data/raw/GB: no .meta.json files" in caplog.text
    save_gb(raw_dir)
    save_ni(raw_dir)
    assert main([], raw_dir=raw_dir, processed_dir=processed_dir) == 0
    assert "parse: GB/example-guide: 5 sections, 26 words" in caplog.text
    assert "parse: done: 1 GB pages, 1 NI pages" in caplog.text
