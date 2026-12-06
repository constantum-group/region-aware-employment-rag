"""`answer()`: the one function that the evaluation and the app call.

The contract is in ARCHITECTURE.md §2.2 (D-new-eval-01); this module is §2.16.
"""

from __future__ import annotations

import time
from typing import Any

from ragdemo.contract import DEFAULT_VERSION, REFUSAL_TEXT, check_answer_inputs
from ragdemo.costs import Call, CallLog, Prices
from ragdemo.generate.baseline import BaselineGenerator
from ragdemo.generate.grounded import (
    GroundedGenerator,
    GroundedV2Generator,
    GroundedV3Generator,
)
from ragdemo.index.chunk import Chunk
from ragdemo.index.embed import Embedder, Hit, VectorIndex
from ragdemo.ingest.raw import Region
from ragdemo.retrieve.hybrid import HybridRetriever
from ragdemo.retrieve.region import RegionRules
from ragdemo.retrieve.rerank import Reranker
from ragdemo.retrieve.vector import VectorRetriever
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
        region = (
            RegionRules.asker(question, asker_region)
            if self.config.region_filter
            else None
        )
        hits, calls = self.retrieve(question, region)
        generated = self.generator.generate(question, [hit.text for hit in hits])
        calls = calls + generated.calls
        return {
            "answer": generated.text,
            "sources": [
                {"url": hit.url, "section": hit.section or "", "text": hit.text}
                for hit in hits
            ],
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


def build(version: str) -> Pipeline:
    """The pipeline of `version`: its settings, its index and the API clients."""
    settings = load(version)
    call_log = CallLog(Prices.load())
    config = settings.config
    index = VectorIndex.load(Chunk.FOLDER / version, config.embedding_model)
    return assemble(
        config,
        VectorRetriever(index, Embedder.connect(settings, call_log)),
        generator_type(config).connect(settings, call_log),
    )


GENERATORS: dict[str, type[BaselineGenerator]] = {
    "baseline": BaselineGenerator,
    "grounded": GroundedGenerator,
    "grounded-v2": GroundedV2Generator,
    "grounded-v3": GroundedV3Generator,
}


def generator_type(config: PipelineConfig) -> type[BaselineGenerator]:
    """The generator of the prompt of the config: the baseline prompt (§2.15), the
    grounded prompt of fix4 (§2.34), of fix5 (§2.35) or of fix7 (§2.36)."""
    return GENERATORS[config.prompt]


def assemble(
    config: PipelineConfig, vector: VectorRetriever, generator: BaselineGenerator
) -> Pipeline:
    """The parts that the config of a version selects (ARCHITECTURE.md §5.5)."""
    retriever: VectorRetriever | HybridRetriever = vector
    if config.fusion_candidates is not None and config.fusion_k is not None:
        retriever = HybridRetriever(vector, config.fusion_candidates, config.fusion_k)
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
