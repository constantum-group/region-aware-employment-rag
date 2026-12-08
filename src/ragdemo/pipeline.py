"""`answer()`: the one function that the evaluation and the app call.

The contract is in ARCHITECTURE.md §2.2 (D-new-eval-01); this module is §2.16.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from typing import Any

from ragdemo.contract import DEFAULT_VERSION, REFUSAL_TEXT, check_answer_inputs
from ragdemo.costs import Call, CallLog, Prices
from ragdemo.generate.baseline import BaselineGenerator, Generated
from ragdemo.generate.grounded import (
    GroundedGenerator,
    GroundedV2Generator,
    GroundedV3Generator,
    GroundedV4Generator,
)
from ragdemo.index.chunk import Chunk
from ragdemo.index.context import SearchLines
from ragdemo.index.embed import Embedder, Hit, VectorIndex
from ragdemo.ingest.raw import Region
from ragdemo.retrieve.hybrid import HybridRetriever
from ragdemo.retrieve.region import RegionRules
from ragdemo.retrieve.rerank import Reranker
from ragdemo.retrieve.vector import VectorRetriever
from ragdemo.retry import Retry
from ragdemo.settings import PipelineConfig, load


class Pipeline:
    """Retrieve, then generate. The result has the keys of §2.2 except
    `latency_ms`, which `answer()` measures."""

    def __init__(
        self,
        retriever: VectorRetriever | HybridRetriever,
        generator: BaselineGenerator,
        config: PipelineConfig,
    ) -> None:
        self.retriever = retriever
        self.generator = generator
        self.config = config
        self.reranker = (
            Reranker(generator.client, config, generator.call_log)
            if config.rerank_model is not None
            else None
        )

    def answer(self, question: str, asker_region: Region | None) -> dict[str, Any]:
        hits, calls = self.retrieve(question, self.region(question, asker_region))
        generated = self.generator.generate(question, [hit.text for hit in hits])
        return self.result(hits, calls, generated)

    def stream(
        self, question: str, asker_region: Region | None
    ) -> Iterator[dict[str, Any]]:
        """The events of `answer_stream` (ARCHITECTURE.md §2.37) without
        `latency_ms`: `sources`, then `text` pieces, then `result`."""
        hits, calls = self.retrieve(question, self.region(question, asker_region))
        yield {"type": "sources", "sources": self.sources(hits)}
        for item in self.generator.stream(question, [hit.text for hit in hits]):
            if isinstance(item, Generated):
                yield {"type": "result", "result": self.result(hits, calls, item)}
            else:
                yield {"type": "text", "text": item}

    def region(self, question: str, asker_region: Region | None) -> Region | None:
        """The region of the retrieval filter (§2.31), or None with no filter."""
        if not self.config.region_filter:
            return None
        return RegionRules.asker(question, asker_region)

    @staticmethod
    def sources(hits: list[Hit]) -> list[dict[str, str]]:
        return [
            {"url": hit.url, "section": hit.section or "", "text": hit.text}
            for hit in hits
        ]

    def result(
        self, hits: list[Hit], calls: list[Call], generated: Generated
    ) -> dict[str, Any]:
        """The result of §2.2 without `latency_ms`."""
        calls = calls + generated.calls
        return {
            "answer": generated.text,
            "sources": self.sources(hits),
            "cited": list(
                dict.fromkeys(hits[number - 1].url for number in generated.markers)
            ),
            "refused": generated.text == REFUSAL_TEXT,
            "tokens": sum(call.input_tokens + call.output_tokens for call in calls),
            "cost_usd": sum(call.cost_usd for call in calls),
        }

    def retrieve(
        self, question: str, region: Region | None
    ) -> tuple[list[Hit], list[Call]]:
        """The `top_k` chunks for the answer and the API calls that found them. With
        a rerank model, the retriever gives `rerank_candidates` chunks and the
        reranker keeps the best `top_k` (§2.33)."""
        if self.reranker is None or self.config.rerank_candidates is None:
            retrieved = self.retriever.retrieve(question, self.config.top_k, region)
            return retrieved.hits, retrieved.calls
        retrieved = self.retriever.retrieve(
            question, self.config.rerank_candidates, region
        )
        hits, calls = self.reranker.rerank(question, retrieved.hits, self.config.top_k)
        return hits, retrieved.calls + calls


def build(version: str, retry: Retry | None = None) -> Pipeline:
    """The pipeline of `version`: its settings, its index and the API clients.
    With `retry` (the app only, §2.37), each API call of the clients goes through
    it; without it, there is no retry (RULES.md §7)."""
    settings = load(version)
    call_log = CallLog(Prices.load())
    config = settings.config
    search = SearchLines.of(config)
    index = VectorIndex.load(Chunk.FOLDER / version, config.embedding_model, search)
    embedder = Embedder.connect(settings, call_log)
    generator = generator_type(config).connect(settings, call_log)
    if retry is not None:
        # Before `assemble`, so that the reranker gets the wrapped client too.
        embedder.client = retry.wrap(embedder.client)
        generator.client = retry.wrap(generator.client)
    return assemble(config, VectorRetriever(index, embedder), generator, search)


GENERATORS: dict[str, type[BaselineGenerator]] = {
    "baseline": BaselineGenerator,
    "grounded": GroundedGenerator,
    "grounded-v2": GroundedV2Generator,
    "grounded-v3": GroundedV3Generator,
    "grounded-v4": GroundedV4Generator,
}


def generator_type(config: PipelineConfig) -> type[BaselineGenerator]:
    """The generator of the prompt of the config: the baseline prompt (§2.15), the
    grounded prompt of fix4 (§2.34), of fix5 (§2.35), of fix7 (§2.36) or of fix9
    (§2.38)."""
    return GENERATORS[config.prompt]


def assemble(
    config: PipelineConfig,
    vector: VectorRetriever,
    generator: BaselineGenerator,
    search: SearchLines | None = None,
) -> Pipeline:
    """The parts that the config of a version selects (ARCHITECTURE.md §5.5). With
    `search` lines for the keyword search (fix10, §2.40), the keyword index holds
    the search texts."""
    retriever: VectorRetriever | HybridRetriever = vector
    if config.fusion_candidates is not None and config.fusion_k is not None:
        keyword_texts = (
            search.texts(vector.index.chunks, "keyword") if search is not None else None
        )
        retriever = HybridRetriever(
            vector, config.fusion_candidates, config.fusion_k, keyword_texts
        )
    return Pipeline(retriever, generator, config)


def answer(
    question: str, asker_region: str | None = None, version: str = DEFAULT_VERSION
) -> dict[str, Any]:
    """The answer to `question` from the pipeline `version` (ARCHITECTURE.md §2.2).

    The baseline does not use `asker_region`; fix2 and later filter the retrieval by
    it (§2.31). A wrong input raises `AnswerInputError` before any setting is read
    and before any API call.
    """
    check_answer_inputs(question, asker_region, version)
    start = time.perf_counter()
    result = build(version).answer(question, asker_region)
    result["latency_ms"] = round((time.perf_counter() - start) * 1000)
    return result


def answer_stream(
    question: str,
    asker_region: str | None = None,
    version: str = DEFAULT_VERSION,
    retry: Retry | None = None,
) -> Iterator[dict[str, Any]]:
    """The answer of `answer()` for the app, as events (ARCHITECTURE.md §2.37,
    PLAN.md R-17): `{"type": "sources", "sources": [...]}` after the retrieval;
    `{"type": "text", "text": <piece>}` for each new piece of the answer text;
    then `{"type": "result", "result": <the 7 keys of §2.2>}`. A wrong input
    raises `AnswerInputError` at once, before the first event."""
    check_answer_inputs(question, asker_region, version)
    return _stream(question, asker_region, version, retry)


def stream_built(
    built: Pipeline, question: str, asker_region: str | None
) -> Iterator[dict[str, Any]]:
    """The events of `answer_stream()` from a pipeline that is already built (the
    app, card RAG 12.3, ARCHITECTURE.md §2.39). `latency_ms` starts at the first
    event, with no build time. The caller checks the inputs first
    (`check_answer_inputs`). The eval does not use this function."""
    start = time.perf_counter()
    yield from _timed(built.stream(question, asker_region), start)


def _stream(
    question: str, asker_region: str | None, version: str, retry: Retry | None
) -> Iterator[dict[str, Any]]:
    start = time.perf_counter()
    yield from _timed(build(version, retry).stream(question, asker_region), start)


def _timed(events: Iterator[dict[str, Any]], start: float) -> Iterator[dict[str, Any]]:
    """The events, with `latency_ms` from `start` in the result."""
    for event in events:
        if event["type"] == "result":
            event["result"]["latency_ms"] = round((time.perf_counter() - start) * 1000)
        yield event
