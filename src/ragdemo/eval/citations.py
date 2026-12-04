"""Citation markers of an answer, and the claim that each marker is attached to.

Card RAG 5.5. The contract is ARCHITECTURE.md §2.20 Part B (made as an isolated component,
RULES.md §6). A citation is a marker `[n]` or a list `[n, m]` in the answer
text; `n` points to `sources[n - 1]`. The claim of a marker is the sentence that
holds it, without markers. `judge.judge_citation` labels each pair.
"""

import re
from typing import NamedTuple

# `[1]`, `[1, 2]`, `[1,2]`. `[note]`, `[1-3]` and `[1.]` are not citations.
MARKER = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
# A sentence ends after `.`, `!` or `?` and white space.
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
# A list prefix at the start of a line: `- `, `* `, `+ `, `1. `, `1) `.
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
NOT_WORD = re.compile(r"[\W_]+")
SPACE_BEFORE_PUNCTUATION = re.compile(r"\s+([.,;:!?])")
# A label word alone is not a claim: a line `Sources: [1] [2]` has no other words.
LABEL_WORDS = frozenset(
    {"source", "sources", "reference", "references", "citation", "citations"}
)


class CitationError(Exception):
    """An answer or a `cited` list that breaks the citation contract."""


class Citation(NamedTuple):
    number: int  # the n of the marker
    url: str | None  # sources[n - 1]["url"], or None when n is not in the source list
    claim: str  # the sentence without markers


def parse_citations(
    answer: str, source_urls: list[str], cited: list[str]
) -> list[Citation]:
    pairs = _pairs(answer)
    citations = [
        Citation(number, _url(number, source_urls), claim) for claim, number in pairs
    ]
    marker_urls = list(dict.fromkeys(c.url for c in citations if c.url is not None))
    cited_in_sources = [url for url in cited if url in source_urls]
    if marker_urls != cited_in_sources:
        raise _error(
            f"the URLs of the markers {marker_urls} are not the URLs of cited "
            f"that are in the sources {cited_in_sources}"
        )
    not_in_sources = dict.fromkeys(url for url in cited if url not in source_urls)
    return citations + [Citation(0, url, "") for url in not_in_sources]


def _error(cause: str) -> CitationError:
    return CitationError(f"citations: {cause}")


def _pairs(answer: str) -> list[tuple[str, int]]:
    """Each (claim, number) pair in the order of the answer, with no repeat."""
    pairs: dict[tuple[str, int], None] = {}
    last_claim: str | None = None
    for line in answer.splitlines():
        line = LIST_ITEM.sub("", line, count=1).strip()
        for sentence in SENTENCE_END.split(line):
            numbers = _numbers(sentence)
            claim = _claim(sentence)
            if _has_words(claim):
                last_claim = claim
            elif numbers:
                if last_claim is None:
                    raise _error(
                        f"the marker in {sentence!r} has no sentence before it"
                    )
                claim = last_claim
            for number in numbers:
                pairs[(claim, number)] = None
    return list(pairs)


def _numbers(sentence: str) -> list[int]:
    numbers = []
    for match in MARKER.finditer(sentence):
        for part in match.group(1).split(","):
            number = int(part)
            if number == 0:
                raise _error(f"the marker {match.group(0)!r} has the number 0")
            numbers.append(number)
    return numbers


def _claim(sentence: str) -> str:
    text = " ".join(MARKER.sub(" ", sentence).split())
    return SPACE_BEFORE_PUNCTUATION.sub(r"\1", text)


def _has_words(claim: str) -> bool:
    words = NOT_WORD.sub(" ", claim).lower().split()
    return any(word not in LABEL_WORDS for word in words)


def _url(number: int, source_urls: list[str]) -> str | None:
    return source_urls[number - 1] if number <= len(source_urls) else None
