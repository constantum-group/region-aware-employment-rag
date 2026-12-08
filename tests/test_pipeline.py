from typing import get_args

import numpy as np
import pytest
from fake_clients import (
    Failing,
    FakeAnthropic,
    FakeOpenAI,
    structured_reply,
    vector_of,
)

from ragdemo import cli, pipeline
from ragdemo.contract import REFUSAL_TEXT, check_answer_function, check_result
from ragdemo.costs import CallLog, Prices
from ragdemo.files import REPO_ROOT
from ragdemo.generate.baseline import BaselineGenerator
from ragdemo.generate.grounded import (
    GroundedGenerator,
    GroundedV2Generator,
    GroundedV3Generator,
    GroundedV4Generator,
)
from ragdemo.index.chunk import Chunk
from ragdemo.index.context import ContextLines, ContextPrompt
from ragdemo.index.embed import Embedder, VectorIndex
from ragdemo.retrieve.vector import VectorRetriever
from ragdemo.settings import PipelineConfig, load_config

URLS = [
    "https://www.gov.uk/rest-breaks-work",
    "https://www.nidirect.gov.uk/articles/rest-breaks-work",
]


def chunks_of(urls, config):
    """One chunk for each URL. A config with the chunker "sections" gives section
    chunks: the gov.uk page is GB, the nidirect page NI."""
    if config.chunker == "fixed":
        return [Chunk(f"{url}#chunk-000", url, f"Text of {url}.") for url in urls]
    return [
        Chunk(
            f"{url}#chunk-000",
            url,
            f"Text of {url}.",
            "Rest breaks",
            f"{url}#breaks",
            "NI" if "nidirect" in url else "GB",
        )
        for url in urls
    ]


class FakeBuild:
    """`pipeline.build` with fake clients and an index of 2 chunks. `versions`
    records each version that was built; `text` is the answer of the model.
    `embed_errors` and `answer_errors` (the retry tests, ARCHITECTURE.md §2.37):
    the errors of the first calls of each built client; `failing` holds the
    `Failing` clients of the last build. With `retry`, the clients are wrapped as
    in `pipeline.build`."""

    def __init__(self, folder):
        self.folder = folder
        self.text = "You get a 20-minute break."
        self.versions = []
        self.embed_errors = []
        self.answer_errors = []
        self.failing = []

    def __call__(self, version, retry=None):
        self.versions.append(version)
        config = load_config(version)
        chunks = chunks_of(URLS, config)
        vectors = np.array([vector_of(part.text) for part in chunks], dtype=np.float32)
        log = CallLog(Prices.load(), self.folder / "calls.jsonl")
        embedder = Embedder(FakeOpenAI(), config, log)
        generator = pipeline.generator_type(config)(
            FakeAnthropic(
                self.text,
                structured=structured_reply(
                    self.text
                    if self.text == REFUSAL_TEXT
                    else self.text.removesuffix(".") + " [1].",
                    self.text == REFUSAL_TEXT,
                ),
            ),
            config,
            log,
        )
        embedder.client = Failing(embedder.client, self.embed_errors)
        generator.client = Failing(generator.client, self.answer_errors)
        self.failing = [embedder.client, generator.client]
        if retry is not None:
            embedder.client = retry.wrap(embedder.client)
            generator.client = retry.wrap(generator.client)
        return pipeline.assemble(
            config, VectorRetriever(VectorIndex(chunks, vectors), embedder), generator
        )


@pytest.fixture
def fake_build(tmp_path, monkeypatch):
    build = FakeBuild(tmp_path)
    monkeypatch.setattr(pipeline, "build", build)
    return build


def test_answer_meets_the_contract_with_fake_clients(fake_build):
    """T-pipeline-01: card RAG 4.6, ARCHITECTURE.md §2.2: the real answer() with
    fake clients passes check_answer_function for baseline and fixed; each wrong
    input raises AnswerInputError before the pipeline is built (no setting read,
    no API call)."""
    for version in ("baseline", "fixed"):
        assert check_answer_function(pipeline.answer, version) == 5
    assert (
        fake_build.versions == ["baseline"] * 3 + ["fixed", "baseline"] + ["fixed"] * 5
    )


def test_result_of_the_baseline(fake_build):
    """T-pipeline-02: card RAG 4.6, D-new-eval-01: the sources are the retrieved
    chunks with section '' (baseline), cited is [], refused is False, tokens and
    cost_usd are the sums of the embed call and the answer call."""
    result = check_result(pipeline.answer("How long is my break?", "GB", "baseline"))
    assert [source.url for source in result.sources] != [] and {
        source.url for source in result.sources
    } == set(URLS)
    assert all(source.section == "" for source in result.sources)
    assert result.cited == [] and result.refused is False
    assert result.tokens == 10 + 1000 + 50
    embed_cost = Prices.load().cost("text-embedding-3-small", 10, 0)
    answer_cost = Prices.load().cost("claude-haiku-5-5", 1000, 50)
    assert result.cost_usd == pytest.approx(embed_cost + answer_cost)


def test_exact_refusal_text_is_refused(fake_build):
    """T-pipeline-03: ARCHITECTURE.md §2.2: refused is True only when the answer is
    exactly the refusal text; a refusal in other words is not refused (D-new-eval-04)."""
    fake_build.text = REFUSAL_TEXT
    assert check_result(pipeline.answer("Minimum wage in France?")).refused is True
    fake_build.text = "I cannot find this in the documents."
    assert check_result(pipeline.answer("Minimum wage in France?")).refused is False


def test_cli_prints_the_answer(fake_build, capsys):
    """T-pipeline-04: card RAG 4.6: `ragdemo ask "question" --region NI --version
    baseline` prints the answer, the numbered source URLs and the numbers, and
    exits with code 0."""
    assert (
        cli.main(
            ["ask", "How long is my break?", "--region", "NI", "--version", "baseline"]
        )
        == 0
    )
    output = capsys.readouterr().out
    assert output.startswith("You get a 20-minute break.\n\nSources:\n[1] https://")
    assert "refused=False tokens=1060" in output
    assert fake_build.versions == ["baseline"]


def test_cli_errors(fake_build, capsys):
    """T-pipeline-05: card RAG 4.6: a wrong input exits with code 1 and logs the
    'pipeline:' cause before any work; a region that is not GB or NI exits with
    code 2 (usage)."""
    assert cli.main(["ask", "  "]) == 1
    assert cli.main(["ask", "Question?", "--version", "fix9"]) == 1
    assert fake_build.versions == []
    with pytest.raises(SystemExit) as stopped:
        cli.main(["ask", "Question?", "--region", "UK"])
    assert stopped.value.code == 2


def test_interface_document_refers_to_the_contract():
    """T-pipeline-06: card RAG 4.6: docs/interface.md exists, refers to
    ARCHITECTURE.md §2.2 and names the 7 result keys and the refusal text."""
    text = (REPO_ROOT / "docs" / "interface.md").read_text("utf-8")
    assert "ARCHITECTURE.md` §2.2" in text
    keys = ["answer", "sources", "cited", "refused", "tokens", "cost_usd", "latency_ms"]
    assert all(f"`{key}`" in text for key in keys)
    assert REFUSAL_TEXT in text


def test_section_of_a_fix1_chunk(fake_build):
    """T-fix1-09: card RAG 7.1 and ARCHITECTURE.md §2.2: a chunk that knows its section gives the gold-source form `<section url>#<anchor>` in sources[].section, and fix1 passes the contract check."""
    result = check_result(pipeline.answer("How long is my break?", None, "fix1"))
    assert {source.section for source in result.sources} == {
        f"{url}#breaks" for url in URLS
    }
    assert check_answer_function(pipeline.answer, "fix1") == 5


@pytest.mark.parametrize(
    ("question", "asker_region", "regions"),
    [
        ("How long is my break?", "NI", {"NI"}),
        ("How long is my break?", "GB", {"GB"}),
        ("I work in Belfast. How long is my break?", None, {"NI"}),
        ("I work in Leeds. How long is my break?", "NI", {"NI"}),
        ("How long is my break?", None, {"GB", "NI"}),
    ],
)
def test_region_filter_of_fix2(fake_build, question, asker_region, regions):
    """T-fix2-01: card RAG 7.2: fix2 retrieves only the chunks of the asker region; the parameter first, else the region in the question, else no filter."""
    result = check_result(pipeline.answer(question, asker_region, "fix2"))
    assert {
        "NI" if "nidirect" in source.url else "GB" for source in result.sources
    } == regions


def test_fix1_does_not_filter(fake_build):
    """T-fix2-02: card RAG 7.2 and D-new-fixes-01: fix1 has no region filter, so an NI asker still gets the GB chunk; fix2 passes the contract check."""
    result = check_result(pipeline.answer("How long is my break?", "NI", "fix1"))
    assert len(result.sources) == 2
    assert check_answer_function(pipeline.answer, "fix2") == 5


def test_fix3a_uses_the_hybrid_search(fake_build):
    """T-fix3a-01: card RAG 7.3 and D-new-fixes-01: fix3a = fix2 + hybrid search; it passes the contract check and keeps the region filter."""
    assert check_answer_function(pipeline.answer, "fix3a") == 5
    result = check_result(pipeline.answer("How long is my break?", "NI", "fix3a"))
    assert {source.url for source in result.sources} == {URLS[1]}


@pytest.mark.parametrize("version", ["fix3b", "fix3b-top6"])
def test_fix3b_reranks_the_candidates(fake_build, version):
    """T-fix3b-06: card RAG 7.4 and D-new-fixes-01: fix3b = fix3a + rerank; the sources are in the order of the reranker, the tokens and the cost include the rerank call (the question vector is in the cache after fix3a), and both variants pass the contract check."""
    assert check_answer_function(pipeline.answer, version) == 5
    plain = check_result(pipeline.answer("How long is my break?", None, "fix3a"))
    reranked = check_result(pipeline.answer("How long is my break?", None, version))
    assert [source.url for source in reranked.sources] == [
        source.url for source in reversed(plain.sources)
    ]
    assert (plain.tokens, reranked.tokens) == (10 + 1050, 1050 + 1050)
    assert reranked.cost_usd > plain.cost_usd


def test_fix4_cites_and_refuses(fake_build):
    """T-fix4-06: card RAG 7.5, ARCHITECTURE.md §2.2 and handover 27 §3: fix4 = fix3b + grounded prompt; `cited` holds the URL of each cited source in the order of the first marker; the exact refusal gives refused true and cited []; it passes the contract check."""
    assert check_answer_function(pipeline.answer, "fix4") == 5
    result = check_result(pipeline.answer("How long is my break?", None, "fix4"))
    assert result.answer == "You get a 20-minute break [1]."
    assert result.cited == [result.sources[0].url]
    assert result.refused is False
    fake_build.text = REFUSAL_TEXT
    refused = check_result(pipeline.answer("Minimum wage in France?", None, "fix4"))
    assert (refused.answer, refused.refused, refused.cited) == (REFUSAL_TEXT, True, [])


@pytest.mark.parametrize("version", ["fix5", "fix5-top8"])
def test_fix5_cites_with_no_rerank(fake_build, version):
    """T-fix5-02: card RAG 7.6, D-new-libraries-03, D-new-final-02 and D-new-fixedv1-01: fix5 = fix3a + the grounded prompt "grounded-v2" (`GroundedV2Generator`); the sources are in the fused order of fix3a (no rerank call), the answer cites them, and both variants pass the contract check."""
    config = load_config(version)
    assert pipeline.generator_type(config) is GroundedV2Generator
    assert pipeline.generator_type(load_config("fix4")) is GroundedGenerator
    assert pipeline.generator_type(load_config("baseline")) is BaselineGenerator
    assert check_answer_function(pipeline.answer, version) == 5
    plain = check_result(pipeline.answer("How long is my break?", None, "fix3a"))
    result = check_result(pipeline.answer("How long is my break?", None, version))
    assert [source.url for source in result.sources] == [
        source.url for source in plain.sources
    ]
    assert result.cited == [result.sources[0].url]


def test_fix7_generator():
    """T-fix7-02: card RAG 7.9, D-new-fixedv1-12: fix7 answers with `GroundedV3Generator`; each prompt name of the settings has a generator (5 names since D-new-fixedv2-07)."""
    assert pipeline.generator_type(load_config("fix7")) is GroundedV3Generator
    assert set(pipeline.GENERATORS) == set(
        get_args(PipelineConfig.model_fields["prompt"].annotation)
    )
    assert set(pipeline.GENERATORS) == {
        "baseline",
        "grounded",
        "grounded-v2",
        "grounded-v3",
        "grounded-v4",
    }


@pytest.mark.parametrize("version", ["fix9a", "fix9b"])
def test_fix9_answers_and_refuses(fake_build, version):
    """T-fix9-07: card RAG 12.5, D-new-fixedv2-07 items A and B, ARCHITECTURE.md §2.2 and §2.38: fix9a and fix9b answer with `GroundedV4Generator`, pass the contract check, cite source 1, and give refused true and cited [] for the exact refusal sentence; the same through answer_stream() (the path of the eval, item C)."""
    assert pipeline.generator_type(load_config(version)) is GroundedV4Generator
    assert check_answer_function(pipeline.answer, version) == 5
    result = check_result(pipeline.answer("How long is my break?", None, version))
    assert result.answer == "You get a 20-minute break [1]."
    assert (result.cited, result.refused) == ([result.sources[0].url], False)
    fake_build.text = REFUSAL_TEXT
    refused = check_result(pipeline.answer("Minimum wage in France?", None, version))
    assert (refused.answer, refused.refused, refused.cited) == (REFUSAL_TEXT, True, [])
    events = list(pipeline.answer_stream("Minimum wage in France?", None, version))
    streamed = check_result(events[-1]["result"])
    assert (streamed.answer, streamed.refused) == (REFUSAL_TEXT, True)


def test_build_of_fix10_uses_the_search_lines(tmp_path, monkeypatch):
    """T-fix10-10: card RAG 12.8, ARCHITECTURE.md §2.16 and §2.40: the real pipeline.build of fix10 loads the index with the search lines of its config and gives the keyword search the search texts when context_use is "keyword" or "both"; the answer gets the chunk texts only. Fake API keys, a fake index and fake lines; no API call."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-anthropic-key")
    config = load_config("fix10").model_copy(update={"context_use": "both"})
    monkeypatch.setattr(pipeline, "load", lambda version: SimpleSettings(config))
    chunks = chunks_of(URLS, config)
    lines = ContextLines.load("claude-haiku-5-5", ContextPrompt.read().sha256, tmp_path)
    for part in chunks:
        lines.add(part, "When do I stop for lunch?")
    lines.save()
    monkeypatch.setattr(ContextLines, "FOLDER", tmp_path)
    loaded = []

    def index(folder, model, search=None):
        loaded.append(search)
        vectors = np.array([vector_of(part.text) for part in chunks], dtype=np.float32)
        return VectorIndex(chunks, vectors)

    monkeypatch.setattr(pipeline.VectorIndex, "load", staticmethod(index))
    built = pipeline.build("fix10")
    assert loaded[0].use == "both" and loaded[0].lines.has(chunks[0])
    assert built.retriever.keyword.search("lunch", 5) == [0, 1]
    built.retriever.vector.embedder.client = FakeOpenAI()
    built.retriever.vector.embedder.call_log = CallLog(
        Prices.load(), tmp_path / "calls.jsonl"
    )
    hits, _ = built.retrieve("lunch", "GB")
    assert [hit.text for hit in hits] == [chunks[0].text]


class SimpleSettings:
    """The settings of `pipeline.build` with a changed config and fake keys."""

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config
        self.openai_api_key = "test-openai-key"
        self.anthropic_api_key = "test-anthropic-key"
