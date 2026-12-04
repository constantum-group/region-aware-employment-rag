"""Unit tests of citations.py (card RAG 5.5, ARCHITECTURE.md §2.20 Part B)."""

import pytest

from ragdemo.eval.citations import Citation, CitationError, parse_citations

GB = "https://www.gov.uk/rest-breaks-work"
NI = "https://www.nidirect.gov.uk/articles/rest-breaks"
SUNDAY = "https://www.gov.uk/sunday-working"
SOURCES = [GB, NI, SUNDAY]


def test_one_marker():
    """T-cite-01: one marker gives one citation with its URL and its sentence."""
    answer = "You get a 20-minute break [1]. Ask your manager."
    assert parse_citations(answer, SOURCES, [GB]) == [
        Citation(1, GB, "You get a 20-minute break.")
    ]


def test_two_markers_in_one_sentence():
    """T-cite-02: two markers in one sentence give two citations of that sentence."""
    answer = "The break is 20 minutes [1] and it can be unpaid [2]."
    claim = "The break is 20 minutes and it can be unpaid."
    assert parse_citations(answer, SOURCES, [GB, NI]) == [
        Citation(1, GB, claim),
        Citation(2, NI, claim),
    ]


@pytest.mark.parametrize("marker", ["[1, 2]", "[1,2]", "[1][2]", "[1] [2]"])
def test_marker_lists(marker):
    """T-cite-03: `[1, 2]` is a list of two numbers, and `[1][2]` is two markers."""
    answer = f"The break is 20 minutes {marker}."
    claim = "The break is 20 minutes."
    assert parse_citations(answer, SOURCES, [GB, NI]) == [
        Citation(1, GB, claim),
        Citation(2, NI, claim),
    ]


def test_same_pair_two_times():
    """T-cite-04: the same (claim, number) pair two times is one citation."""
    answer = "The break is 20 minutes [1] [1, 1]."
    assert parse_citations(answer, SOURCES, [GB]) == [
        Citation(1, GB, "The break is 20 minutes.")
    ]


def test_marker_at_sentence_start():
    """T-cite-20: a marker at the start of a sentence with other words belongs to
    that sentence."""
    answer = "[1] The break is 20 minutes."
    assert parse_citations(answer, SOURCES, [GB]) == [
        Citation(1, GB, "The break is 20 minutes.")
    ]


def test_same_number_in_two_sentences():
    """T-cite-05: the same number in two sentences gives two citations."""
    answer = "The break is 20 minutes [1]. It is one break [1]."
    assert parse_citations(answer, SOURCES, [GB]) == [
        Citation(1, GB, "The break is 20 minutes."),
        Citation(1, GB, "It is one break."),
    ]


@pytest.mark.parametrize(
    "answer",
    [
        "The break is 20 minutes.\n[1]",
        "The break is 20 minutes.\n\nSources: [1]",
        "The break is 20 minutes. [1]",
        "The break is 20 minutes.\n**Sources:** [1]",
    ],
)
def test_marker_on_its_own(answer):
    """T-cite-06: a marker in a sentence with no other words belongs to the
    sentence before it."""
    assert parse_citations(answer, SOURCES, [GB]) == [
        Citation(1, GB, "The break is 20 minutes.")
    ]


def test_sources_line_after_several_sentences():
    """T-cite-07: a line `Sources: [1] [2]` gives both numbers to the last sentence."""
    answer = "The break is 20 minutes [1]. Ask Acas.\nSources: [1] [2]"
    assert parse_citations(answer, SOURCES, [GB, NI]) == [
        Citation(1, GB, "The break is 20 minutes."),
        Citation(1, GB, "Ask Acas."),
        Citation(2, NI, "Ask Acas."),
    ]


@pytest.mark.parametrize("answer", ["[1]", "\n[2]", "Sources: [1]\nThe break is 20."])
def test_marker_with_no_sentence_before(answer):
    """T-cite-08: a marker in a sentence with no other words and with no sentence
    before it is a CitationError."""
    with pytest.raises(CitationError, match=r"^citations: .*no sentence before"):
        parse_citations(answer, SOURCES, [GB])


@pytest.mark.parametrize("marker", ["[0]", "[1, 0]", "[00]"])
def test_marker_number_zero(marker):
    """T-cite-09: a marker number 0 is a CitationError."""
    with pytest.raises(CitationError, match=r"^citations: .*number 0"):
        parse_citations(f"The break is 20 minutes {marker}.", SOURCES, [GB])


def test_number_outside_the_list():
    """T-cite-10: a number that is not in the source list gives url None."""
    answer = "The break is 20 minutes [1]. You can work on Sundays [7]."
    assert parse_citations(answer, SOURCES, [GB]) == [
        Citation(1, GB, "The break is 20 minutes."),
        Citation(7, None, "You can work on Sundays."),
    ]


def test_cited_in_a_different_order():
    """T-cite-11: `cited` in a different order than the first markers is an error;
    the text gives both lists."""
    answer = "The break is 20 minutes [1]. It can be unpaid [2]."
    with pytest.raises(CitationError) as info:
        parse_citations(answer, SOURCES, [NI, GB])
    text = str(info.value)
    assert text.startswith("citations: ")
    assert f"[{GB!r}, {NI!r}]" in text
    assert f"[{NI!r}, {GB!r}]" in text


@pytest.mark.parametrize("cited", [[], [GB, NI], [NI], [GB, GB]])
def test_cited_differs(cited):
    """T-cite-12: a `cited` list with a missing, an extra or a repeated URL is an
    error."""
    with pytest.raises(CitationError, match=r"^citations: "):
        parse_citations("The break is 20 minutes [1].", SOURCES, cited)


def test_cited_url_not_in_sources():
    """T-cite-13: a `cited` URL that is not in the sources gives Citation(0, url, "")
    after the marker citations."""
    other = "https://www.gov.uk/holiday-entitlement-rights"
    answer = "The break is 20 minutes [1]."
    assert parse_citations(answer, SOURCES, [other, GB]) == [
        Citation(1, GB, "The break is 20 minutes."),
        Citation(0, other, ""),
    ]


def test_no_marker_baseline():
    """T-cite-14: an answer with no marker and `cited` [] (the baseline) gives []."""
    answer = "You get a **20-minute** break.\n\n- **Pay:** It can be unpaid."
    assert parse_citations(answer, SOURCES, []) == []


def test_bullet_list():
    """T-cite-15: markers in a bullet list and a numbered list; the list prefix is
    not part of the claim."""
    answer = (
        "Your rights:\n"
        "- **Timing:** Take it in one go [1].\n"
        "* It can be unpaid [2]\n"
        "1. Sunday work depends on the date you started [3]."
    )
    assert parse_citations(answer, SOURCES, [GB, NI, SUNDAY]) == [
        Citation(1, GB, "**Timing:** Take it in one go."),
        Citation(2, NI, "It can be unpaid"),
        Citation(3, SUNDAY, "Sunday work depends on the date you started."),
    ]


@pytest.mark.parametrize(
    "text", ["[note]", "[1-3]", "[1.]", "[a]", "[ 1 ]", "[see 1]", "[1,]"]
)
def test_brackets_that_are_not_citations(text):
    """T-cite-16: a text in square brackets that is not the marker form is not a
    citation and stays in the claim."""
    answer = f"The break is 20 minutes {text}."
    assert parse_citations(answer, SOURCES, []) == []


def test_brackets_in_a_claim():
    """T-cite-17: a text in square brackets that is not a citation stays in the
    claim of a real marker."""
    answer = "The break is 20 minutes [note] [1]."
    assert parse_citations(answer, SOURCES, [GB]) == [
        Citation(1, GB, "The break is 20 minutes [note].")
    ]


def test_sentence_split():
    """T-cite-18: the answer splits into sentences after `.`, `!` or `?` and white
    space; a marker belongs to its own sentence."""
    answer = "Is it paid? No [2]! The break is 20 minutes [1]."
    assert parse_citations(answer, SOURCES, [NI, GB]) == [
        Citation(2, NI, "No!"),
        Citation(1, GB, "The break is 20 minutes."),
    ]


def test_repeated_source_url():
    """T-cite-19: two sources with the same URL (two chunks of one page) give one
    URL in the check against `cited`."""
    sources = [GB, NI, GB]
    answer = "The break is 20 minutes [1]. It is one break [3]."
    assert parse_citations(answer, sources, [GB]) == [
        Citation(1, GB, "The break is 20 minutes."),
        Citation(3, GB, "It is one break."),
    ]
