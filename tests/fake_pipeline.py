"""A fake `answer()` for the unit tests: no model, no API call (RULES.md §5.4).

It obeys the contract of ARCHITECTURE.md §2.2. The contract test and the runner
tests use it until the real pipeline exists (card RAG 4.6).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ragdemo.contract import (
    CONFIG_DIR,
    DEFAULT_VERSION,
    REFUSAL_TEXT,
    check_answer_inputs,
)

# A question that holds this text gets a refusal.
REFUSE_MARKER = "[refuse]"
FAKE_URL = {
    "GB": "https://www.gov.uk/fake-page",
    "NI": "https://www.nidirect.gov.uk/articles/fake-page",
}


class FakePipeline:
    """A callable with the signature of `answer()`. `calls` records each call
    that passed the input check."""

    def __init__(self, config_dir: Path = CONFIG_DIR) -> None:
        self.config_dir = config_dir
        self.calls: list[tuple[str, str | None, str]] = []

    def __call__(
        self,
        question: str,
        asker_region: str | None = None,
        version: str = DEFAULT_VERSION,
    ) -> dict[str, Any]:
        check_answer_inputs(question, asker_region, version, config_dir=self.config_dir)
        self.calls.append((question, asker_region, version))
        url = FAKE_URL[asker_region or "GB"]
        sources = [
            {"url": url, "section": f"{url}#part-1", "text": "Fake passage one."},
            {"url": url, "section": "", "text": "Fake passage two."},
        ]
        if REFUSE_MARKER in question:
            return {
                "answer": REFUSAL_TEXT,
                "sources": sources,
                "cited": [],
                "refused": True,
                "tokens": 120,
                "cost_usd": 0.00002,
                "latency_ms": 5,
            }
        return {
            "answer": f"Fake answer for {asker_region or 'no region'} [1].",
            "sources": sources,
            "cited": [url],
            "refused": False,
            "tokens": 150,
            "cost_usd": 0.00003,
            "latency_ms": 7,
        }
