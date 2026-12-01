import csv
import hashlib
import json

from ragdemo.ingest import manifest, parse
from ragdemo.ingest.raw import RawFile, save_page

GB_URL = "https://www.gov.uk/example-answer"
NI_URL = "https://www.nidirect.gov.uk/articles/example-page"
FETCHED_AT = "2026-11-29T15:00:00Z"
# Hand-made samples with the structure of the real pages (D-new-parser-01).
GB_PAGE = {
    "title": "Example answer",
    "schema_name": "answer",
    "details": {"body": "<p>One two three.</p><h2>Rates</h2><p>Four five.</p>"},
}
NI_HTML = (
    '<html><body><article id="main-article"><h1>Example page</h1>'
    "<p>Six seven.</p><h2>Your rights</h2><p>Eight.</p></article></body></html>"
)


def test_manifest_reads_the_parser_output(tmp_path):
    """T-ingest-01: RULES.md §6 step 4 (integration of the manifest writer): the
    manifest writer reads the files of the parser as they are, and its row agrees
    with them (ARCHITECTURE.md §2.4, §2.6)."""
    raw, processed = tmp_path / "raw", tmp_path / "processed"
    for region, slug, url, name, data in (
        ("GB", "example-answer", GB_URL, "example-answer.json", json.dumps(GB_PAGE)),
        ("NI", "example-page", NI_URL, "example-page.html", NI_HTML),
    ):
        save_page(
            raw / region,
            url=url,
            region=region,
            slug=slug,
            fetched_at=FETCHED_AT,
            attempts=1,
            files=[RawFile(name, url, "text/plain", data.encode())],
        )
    topics = tmp_path / "topics.csv"
    topics.write_text(
        f"topic,gb_urls,ni_urls,difference\nexample,{GB_URL},{NI_URL},same\n",
        encoding="utf-8",
    )
    parse.run(raw_dir=raw, processed_dir=processed)
    out = tmp_path / "manifest.csv"
    assert manifest.run(
        raw_dir=raw, processed_dir=processed, topics_path=topics, manifest_path=out
    ) == {"GB": 1, "NI": 1}
    rows = list(csv.DictReader(out.open(encoding="utf-8", newline="")))
    gb_file = processed / "GB" / "example-answer.json"
    assert rows[0] == {
        "slug": "example-answer",
        "url": GB_URL,
        "region": "GB",
        "title": "Example answer",
        "words": "5",
        "fetched_at": FETCHED_AT,
        "raw_sha256": hashlib.sha256(
            (raw / "GB" / "example-answer.meta.json").read_bytes()
        ).hexdigest(),
        "processed_sha256": hashlib.sha256(gb_file.read_bytes()).hexdigest(),
    }
    assert (rows[1]["slug"], rows[1]["title"], rows[1]["words"]) == (
        "example-page",
        "Example page",
        "3",
    )
