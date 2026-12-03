import pytest

from ragdemo.eval.hit import GoldSection, HitError, Source, score

PAGE = "https://www.gov.uk/handing-in-your-notice"
PART = PAGE + "/giving-notice"
REST = "https://www.gov.uk/rest-breaks-work"
NI_REST = "https://www.nidirect.gov.uk/articles/rest-breaks"

NOTICE = (
    "You must give at least one week's notice if you've been in your job for more "
    "than a month. Your contract will tell you if you need to give notice in writing."
)
LONG = " ".join(
    f"Sentence number {n} of a long section about rest breaks." for n in range(40)
)


def gold(source, page_url, text):
    return GoldSection(source, page_url, text)


def test_page_hit_on_the_page_url():
    """T-hit-01: card RAG 5.4: a source with the URL of the gold page is a page hit."""
    result = score([Source(REST, "", "x")], [gold(REST + "#a", REST, "y")], 200)
    assert result.page_hit and result.all_pages and result.source_count == 1


def test_page_hit_on_a_guide_part_and_no_prefix_match():
    """T-hit-02: card RAG 5.4, ARCHITECTURE.md §2.17: a GOV.UK guide part URL matches its page
    in both directions of use (gold on the part, source on the page is the baseline
    case through page_url); a URL that only starts with the same letters does not."""
    part_gold = gold(PART + "#giving-notice", PAGE, NOTICE)
    assert score([Source(PAGE, "", NOTICE)], [part_gold], 200).page_hit
    assert score([Source(PART, "", NOTICE)], [part_gold], 200).page_hit
    other = Source(PAGE + "-x", "", NOTICE)
    assert not score([other], [part_gold], 200).page_hit


def test_section_hit_when_the_chunk_holds_a_short_section():
    """T-hit-03: card RAG 5.4: a chunk that holds all of a section shorter than
    min_chars is a section hit."""
    chunk = "Overview text.\n\n" + NOTICE + "\n\nNext section text."
    result = score([Source(PAGE, "", chunk)], [gold(PART + "#g", PAGE, NOTICE)], 200)
    assert len(NOTICE) < 200 and result.section_hit and result.all_sections


def test_section_hit_when_a_long_section_is_split():
    """T-hit-04: card RAG 5.4: a long section split over two chunks is a hit for a
    chunk that holds at least min_chars of it."""
    half = LONG[len(LONG) // 2 :]
    result = score([Source(REST, "", half)], [gold(REST + "#a", REST, LONG)], 200)
    assert result.section_hit


def test_no_section_hit_on_a_short_common_span():
    """T-hit-05: card RAG 5.4, ARCHITECTURE.md §2.17: a chunk on the gold page that shares less
    than min_chars of a long section is a page hit, not a section hit."""
    chunk = "Other text. " + LONG[:150] + " Other text."
    result = score([Source(REST, "", chunk)], [gold(REST + "#a", REST, LONG)], 200)
    assert result.page_hit and not result.section_hit


def test_section_hit_needs_the_gold_page():
    """T-hit-06: card RAG 5.4, ARCHITECTURE.md §2.17: the same text on a page of the other
    region is not a hit (no page match, no section match)."""
    result = score([Source(NI_REST, "", LONG)], [gold(REST + "#a", REST, LONG)], 200)
    assert not result.page_hit and not result.section_hit


def test_all_sources_for_a_multi_page_question():
    """T-hit-07: card RAG 5.4 "all gold sources retrieved": with 2 gold sections and
    only 1 in the sources, section_hit is true and all_sections is false."""
    golds = [gold(PART + "#g", PAGE, NOTICE), gold(REST + "#a", REST, LONG)]
    result = score([Source(PAGE, "", NOTICE)], golds, 200)
    assert result.section_hit and not result.all_sections
    assert result.page_hit and not result.all_pages
    both = score([Source(PAGE, "", NOTICE), Source(REST, "", LONG)], golds, 200)
    assert both.all_sections and both.all_pages


def test_white_space_is_ignored():
    """T-hit-08: ARCHITECTURE.md §2.17: runs of white space are one space for the compare."""
    chunk = NOTICE.replace(" ", "\n  ")
    assert score(
        [Source(PAGE, "", chunk)], [gold(PART + "#g", PAGE, NOTICE)], 200
    ).section_hit


def test_header_and_section_key_do_not_change_the_rule():
    """T-hit-09: ARCHITECTURE.md §2.17: a fixed-version chunk with a header and a section key
    gets the same result as a baseline chunk with the same text."""
    fixed = Source(
        PART,
        PART + "#giving-notice",
        "[GB] Handing in your notice › Giving notice\n" + NOTICE,
    )
    wrong_label = Source(PAGE, PART + "#other", NOTICE)
    target = [gold(PART + "#giving-notice", PAGE, NOTICE)]
    assert score([fixed], target, 200).section_hit
    assert score([wrong_label], target, 200).section_hit


@pytest.mark.parametrize(
    ("golds", "min_chars", "message"),
    [
        ([], 200, "no gold source"),
        ([gold(REST + "#a", REST, LONG)], 0, "positive integer"),
        ([gold(REST + "#a", REST, LONG)], True, "positive integer"),
        ([gold(REST + "#a", "", LONG)], 200, "page URL is empty"),
        ([gold(REST + "#a", REST, "  \n")], 200, "section text is empty"),
    ],
)
def test_wrong_input_fails_loudly(golds, min_chars, message):
    """T-hit-10: ARCHITECTURE.md §2.17 errors, RULES.md §7: a wrong input raises HitError with
    the module name and the cause."""
    with pytest.raises(HitError, match=f"hit: .*{message}"):
        score([Source(REST, "", LONG)], golds, min_chars)
