import csv

import pytest

from ragdemo.ingest.topics import TOPICS_CSV, Topic, load_topics

PREFIXES = {"gb_urls": "https://www.gov.uk/", "ni_urls": "https://www.nidirect.gov.uk/"}


def read_topics():
    with TOPICS_CSV.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


def test_topics_csv_has_urls_for_each_region():
    """T-topics-01: each topic has one or more URLs for each region.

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
    """T-topics-02: each topic has a difference value.

    Requirement (D-new-topics-02): the value is "same", or it starts with
    "NI: " and holds "; GB: " (the NI rule first, then the GB rule).
    """
    _, rows = read_topics()
    for row in rows:
        value = row["difference"]
        if value != "same":
            assert value.startswith("NI: "), f"{row['topic']}: {value}"
            assert "; GB: " in value, f"{row['topic']}: {value}"


class TopicsError(Exception):
    pass


def test_load_topics_contract(tmp_path):
    """T-topics-03: ARCHITECTURE.md §2.5 (`load_topics`): the topics in file order,
    each with its GB and NI URLs split at `;` and its difference value; a missing file
    or column raises the error class of the caller with its context."""
    path = tmp_path / "topics.csv"
    path.write_text(
        "topic,gb_urls,ni_urls,difference\n"
        "a,https://www.gov.uk/a,https://www.nidirect.gov.uk/articles/a,same\n"
        "b,https://www.gov.uk/b,https://www.nidirect.gov.uk/articles/b1;"
        "https://www.nidirect.gov.uk/articles/b2,NI: x; GB: y\n",
        encoding="utf-8",
    )
    assert load_topics(path, "x: topics.csv", TopicsError) == [
        Topic(
            "a",
            {
                "GB": ("https://www.gov.uk/a",),
                "NI": ("https://www.nidirect.gov.uk/articles/a",),
            },
            "same",
        ),
        Topic(
            "b",
            {
                "GB": ("https://www.gov.uk/b",),
                "NI": (
                    "https://www.nidirect.gov.uk/articles/b1",
                    "https://www.nidirect.gov.uk/articles/b2",
                ),
            },
            "NI: x; GB: y",
        ),
    ]
    path.write_text("topic,gb_urls\na,https://www.gov.uk/a\n", encoding="utf-8")
    with pytest.raises(
        TopicsError, match="x: topics.csv: column not found: ni_urls, difference"
    ):
        load_topics(path, "x: topics.csv", TopicsError)
    with pytest.raises(TopicsError, match="x: topics.csv: file not found"):
        load_topics(tmp_path / "none.csv", "x: topics.csv", TopicsError)
