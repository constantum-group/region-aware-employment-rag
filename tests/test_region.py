import numpy as np
import pytest
from fake_clients import vector_of

from ragdemo.index.chunk import Chunk
from ragdemo.index.embed import EmbedError, VectorIndex
from ragdemo.retrieve.region import RegionRules


@pytest.mark.parametrize(
    ("question", "region"),
    [
        ("I work in Belfast. Can I opt out?", "NI"),
        ("I work in Northern Ireland.", "NI"),
        ("My employer is in Derry/Londonderry.", "NI"),
        ("Is this the rule in NI?", "NI"),
        ("I work in a shop in LISBURN.", "NI"),
        ("I work in Manchester.", "GB"),
        ("Is this the same in Scotland?", "GB"),
        ("I work in Cardiff, Wales.", "GB"),
        ("Does this apply in GB?", "GB"),
        ("How long is my rest break?", None),
        ("I work in Belfast but my employer is in London.", None),
        ("Do I pay NI contributions on holiday pay?", None),
        ("Where do I find my NI number?", None),
        ("I work in Bangor.", None),
        ("I work in Newcastle.", None),
        ("I am a ni worker in gb terms", None),
        ("I work in Newcastleton.", None),
    ],
)
def test_detect_region(question, region):
    """T-fix2-03: card RAG 7.2 "detect from the question (simple rules)": the region of the places in the question; none for no place, places of both regions, National Insurance ("NI number", "NI contributions"), "Bangor" and "Newcastle" (towns in NI and in GB), lower case "ni"/"gb", or part of a word."""
    assert RegionRules.detect(question) == region


def test_parameter_first():
    """T-fix2-04: card RAG 7.2 "explicit asker_region param first": the parameter wins over a place in the question."""
    assert RegionRules.asker("I work in Leeds.", "NI") == "NI"
    assert RegionRules.asker("I work in Leeds.", None) == "GB"
    assert RegionRules.asker("How long is my break?", None) is None


def index_of(regions):
    chunks = [
        Chunk(
            f"https://example/{n}#chunk-000",
            f"https://example/{n}",
            f"Text {n}.",
            "T",
            f"https://example/{n}#a",
            region,
        )
        for n, region in enumerate(regions)
    ]
    return VectorIndex(
        chunks, np.array([vector_of(part.text) for part in chunks], dtype=np.float32)
    )


def test_search_with_region():
    """T-fix2-05: card RAG 7.2 "filter retrieval to the asker's region", D-new-libraries-01: a mask keeps only the chunks of the region, best first; with no region, each chunk."""
    index = index_of(["GB", "NI", "GB", "NI", "GB"])
    vector = vector_of("Text 2.")
    found = index.search(vector, 10, "GB")
    assert found[0].chunk_id == "https://example/2#chunk-000"
    assert {hit.chunk_id.split("/")[-1][0] for hit in found} == {"0", "2", "4"}
    assert len(index.search(vector, 2, "NI")) == 2
    assert len(index.search(vector, 10)) == 5


def test_search_with_region_needs_regions():
    """T-fix2-06: §2.31: a region filter on chunks with no region (the baseline chunker) stops with the module and the cause."""
    chunks = [Chunk("https://example/a#chunk-000", "https://example/a", "Text.")]
    index = VectorIndex(chunks, np.array([vector_of("Text.")], dtype=np.float32))
    with pytest.raises(
        EmbedError, match="embed: a region filter needs chunks with a region"
    ):
        index.search(vector_of("Text."), 4, "GB")
