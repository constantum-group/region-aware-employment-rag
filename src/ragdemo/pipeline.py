"""`answer()`: the one function that the evaluation and the app call.

The contract is in ARCHITECTURE.md §2.2 (D-new-eval-01); this module is §2.16.
"""

from __future__ import annotations

import time
from typing import Any

from ragdemo.contract import DEFAULT_VERSION, REFUSAL_TEXT, check_answer_inputs
from ragdemo.costs import CallLog, Prices
from ragdemo.generate.baseline import BaselineGenerator
from ragdemo.index.chunk import Chunk
from ragdemo.index.embed import Embedder, VectorIndex
from ragdemo.ingest.raw import Region
from ragdemo.retrieve.hybrid import HybridRetriever
from ragdemo.retrieve.region import RegionRules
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

    def answer(self, question: str, asker_region: Region | None) -> dict[str, Any]:
        region = (
            RegionRules.asker(question, asker_region)
            if self.config.region_filter
            else None
        )
        retrieved = self.retriever.retrieve(question, self.config.top_k, region)
        generated = self.generator.generate(
            question, [hit.text for hit in retrieved.hits]
        )
        calls = retrieved.calls + generated.calls
        return {
            "answer": generated.text,
            "sources": [
                {"url": hit.url, "section": hit.section or "", "text": hit.text}
                for hit in retrieved.hits
            ],
            "cited": [],
            "refused": generated.text == REFUSAL_TEXT,
            "tokens": sum(call.input_tokens + call.output_tokens for call in calls),
            "cost_usd": sum(call.cost_usd for call in calls),
        }


def build(version: str) -> Pipeline:
    """The pipeline of `version`: its settings, its index and the API clients."""
    settings = load(version)
    call_log = CallLog(Prices.load())
    config = settings.config
    index = VectorIndex.load(Chunk.FOLDER / version, config.embedding_model)
    return assemble(
        config,
        VectorRetriever(index, Embedder.connect(settings, call_log)),
        BaselineGenerator.connect(settings, call_log),
    )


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
