import csv
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TOPICS_CSV = REPO_ROOT / "data" / "topics.csv"
PREFIXES = {"gb_urls": "https://www.gov.uk/", "ni_urls": "https://www.nidirect.gov.uk/"}


def test_topics_csv_has_urls_for_each_region():
    """T-topics-01: RAG 2.1 "Done when": each topic in data/topics.csv has one or more URLs per region.

    Requirement (ARCHITECTURE §1, handover 03): columns topic, gb_urls, ni_urls;
    12 to 15 topics; no duplicate topic; URLs separated by ";"; each GB URL on
    www.gov.uk and each NI URL on www.nidirect.gov.uk.
    """
    with TOPICS_CSV.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == ["topic", "gb_urls", "ni_urls"]
        rows = list(reader)

    topics = [row["topic"] for row in rows]
    assert 12 <= len(topics) <= 15
    assert len(set(topics)) == len(topics)
    for row in rows:
        assert row["topic"] == row["topic"].strip().lower() != ""
        for column, prefix in PREFIXES.items():
            urls = row[column].split(";")
            assert urls != [""], f"{row['topic']}: no URL in {column}"
            for url in urls:
                assert url.startswith(prefix), (
                    f"{row['topic']}: {url} is not on {prefix}"
                )
                assert url == url.strip() and len(url) > len(prefix)
