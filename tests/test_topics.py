import csv
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
TOPICS_CSV = REPO_ROOT / "data" / "topics.csv"
PREFIXES = {"gb_urls": "https://www.gov.uk/", "ni_urls": "https://www.nidirect.gov.uk/"}


def read_topics():
    with TOPICS_CSV.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


def test_topics_csv_has_urls_for_each_region():
    """T-topics-01: RAG 2.1 "Done when": each topic has one or more URLs per region.

    Requirement (ARCHITECTURE §1, D-new-topics-01, D-new-topics-03): columns
    topic, gb_urls, ni_urls, difference; 12 to 20 topics; no duplicate topic;
    URLs separated by ";"; each GB URL on www.gov.uk and each NI URL on
    www.nidirect.gov.uk.
    """
    fieldnames, rows = read_topics()
    assert fieldnames == ["topic", "gb_urls", "ni_urls", "difference"]

    topics = [row["topic"] for row in rows]
    assert 12 <= len(topics) <= 20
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


def test_topics_csv_has_a_difference_for_each_topic():
    """T-topics-02: RAG 2.2 "Done when": each topic has a difference value.

    Requirement (D-new-topics-02): the value is "same", or it starts with
    "NI: " and holds "; GB: " (the NI rule first, then the GB rule).
    """
    _, rows = read_topics()
    for row in rows:
        value = row["difference"]
        if value != "same":
            assert value.startswith("NI: "), f"{row['topic']}: {value}"
            assert "; GB: " in value, f"{row['topic']}: {value}"
