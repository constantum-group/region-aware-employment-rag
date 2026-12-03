"""Fake OpenAI and Anthropic clients for the unit tests: no network, no API call
(RULES.md §5.4). They have only the parts of the SDK clients that the pipeline
uses, and they record each request.
"""

from __future__ import annotations

from types import SimpleNamespace

from ragdemo.files import sha256


def vector_of(text: str) -> list[float]:
    """A fixed 8-number vector for a text: the same text gives the same vector."""
    digest = bytes.fromhex(sha256(text.encode("utf-8")))
    return [byte - 128.0 for byte in digest[:8]]


class FakeOpenAI:
    """`client.embeddings.create(model, input)`. A text in `vectors` gets that
    vector; each other text gets `vector_of(text)`. Each text costs 10 tokens."""

    def __init__(self, vectors: dict[str, list[float]] | None = None) -> None:
        self.vectors = vectors or {}
        self.requests: list[list[str]] = []
        self.embeddings = SimpleNamespace(create=self._create)

    def _create(self, *, model: str, input: list[str]) -> SimpleNamespace:
        self.requests.append(list(input))
        data = [
            SimpleNamespace(
                index=number, embedding=self.vectors.get(text) or vector_of(text)
            )
            for number, text in reversed(list(enumerate(input)))
        ]
        return SimpleNamespace(
            data=data, usage=SimpleNamespace(prompt_tokens=10 * len(input))
        )


class FakeAnthropic:
    """`client.messages.create(**request)`. It answers with `text` and
    `stop_reason`, with 1,000 input tokens and 50 output tokens."""

    def __init__(
        self, text: str = "You get a 20-minute break.", stop_reason: str = "end_turn"
    ) -> None:
        self.text = text
        self.stop_reason = stop_reason
        self.requests: list[dict] = []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **request: object) -> SimpleNamespace:
        self.requests.append(request)
        content = [
            SimpleNamespace(type="thinking", thinking=""),
            SimpleNamespace(type="text", text=self.text),
        ]
        return SimpleNamespace(
            content=content,
            stop_reason=self.stop_reason,
            usage=SimpleNamespace(input_tokens=1000, output_tokens=50),
        )


class FakeOpenAIJudge:
    """`client.responses.create(**request)`. It replies with `text` and `status`,
    with 800 input tokens and 40 output tokens."""

    def __init__(
        self,
        text: str = '{"label": "answered", "reason": "It answers."}',
        status: str = "completed",
    ) -> None:
        self.text = text
        self.status = status
        self.requests: list[dict] = []
        self.responses = SimpleNamespace(create=self._create)

    def _create(self, **request: object) -> SimpleNamespace:
        self.requests.append(request)
        return SimpleNamespace(
            status=self.status,
            incomplete_details=(
                None
                if self.status == "completed"
                else SimpleNamespace(reason="max_output_tokens")
            ),
            output_text=self.text,
            usage=SimpleNamespace(input_tokens=800, output_tokens=40),
        )
