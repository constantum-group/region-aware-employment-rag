"""Fake OpenAI and Anthropic clients for the unit tests: no network, no API call
(RULES.md §5.4). They have only the parts of the SDK clients that the pipeline
uses, and they record each request.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from types import SimpleNamespace
from typing import Self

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


def reversed_ranking(request: dict) -> str:
    """The reply of a rerank request: the passage numbers `[n]` of the message,
    last first."""
    numbers = re.findall(
        r"^\[(\d+)\] ", request["messages"][0]["content"], re.MULTILINE
    )
    return json.dumps({"ranking": [int(number) for number in reversed(numbers)]})


def structured_reply(answer: str, refused: bool = False) -> Callable[[dict], str]:
    """The replies of a structured request: a rerank request gets
    `reversed_ranking`, a grounded answer request gets `answer`, and `refused`
    when its schema has that key (the reply of grounded-v4 has no `refused`)."""

    def reply(request: dict) -> str:
        schema = request["output_config"]["format"]["schema"]
        if "ranking" in schema["properties"]:
            return reversed_ranking(request)
        if "refused" not in schema["properties"]:
            return json.dumps({"answer": answer})
        return json.dumps({"answer": answer, "refused": refused})

    return reply


class FakeAnthropic:
    """`client.messages.create(**request)`. It answers with `text` and
    `stop_reason`, with 1,000 input tokens and 50 output tokens. A request with a
    JSON schema (`output_config.format`) gets `structured(request)` when it is
    given."""

    def __init__(
        self,
        text: str = "You get a 20-minute break.",
        stop_reason: str = "end_turn",
        structured: Callable[[dict], str] | None = None,
    ) -> None:
        self.text = text
        self.stop_reason = stop_reason
        self.structured = structured
        self.requests: list[dict] = []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **request: object) -> SimpleNamespace | FakeStream:
        self.requests.append(request)
        output = request.get("output_config")
        text = (
            self.structured(request)
            if self.structured is not None
            and isinstance(output, dict)
            and "format" in output
            else self.text
        )
        if request.get("stream") is True:
            return FakeStream(text, self.stop_reason)
        content = [
            SimpleNamespace(type="thinking", thinking=""),
            SimpleNamespace(type="text", text=text),
        ]
        return SimpleNamespace(
            content=content,
            stop_reason=self.stop_reason,
            usage=SimpleNamespace(input_tokens=1000, output_tokens=50),
        )


class FakeStream:
    """The raw events of a streamed `messages.create` (`stream=True`): the
    message start with 1,000 input tokens, one thinking piece, the text in pieces
    of `size` characters, the stop reason with 50 output tokens. `fail_after`
    pieces of text, it raises `error` (an error in the middle of the stream).
    It is a context manager, as the SDK stream; `closed` shows the close."""

    def __init__(
        self,
        text: str,
        stop_reason: str = "end_turn",
        size: int = 7,
        fail_after: int | None = None,
        error: Exception | None = None,
    ) -> None:
        self.text = text
        self.stop_reason = stop_reason
        self.size = size
        self.fail_after = fail_after
        self.error = error
        self.closed = False

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exception: object) -> None:
        self.closed = True

    def __iter__(self):
        yield SimpleNamespace(
            type="message_start",
            message=SimpleNamespace(usage=SimpleNamespace(input_tokens=1000)),
        )
        yield SimpleNamespace(
            type="content_block_delta",
            delta=SimpleNamespace(type="thinking_delta", thinking="Thinking."),
        )
        pieces = [
            self.text[start : start + self.size]
            for start in range(0, len(self.text), self.size)
        ]
        for number, piece in enumerate(pieces):
            if self.fail_after is not None and number == self.fail_after:
                raise self.error or RuntimeError("fake stream: stopped")
            yield SimpleNamespace(
                type="content_block_delta",
                delta=SimpleNamespace(type="text_delta", text=piece),
            )
        yield SimpleNamespace(
            type="message_delta",
            delta=SimpleNamespace(stop_reason=self.stop_reason),
            usage=SimpleNamespace(output_tokens=50),
        )
        yield SimpleNamespace(type="message_stop")


class Failing:
    """A fake client whose first `failures` calls of `messages.create` or
    `embeddings.create` raise the next error of `errors`; then the call goes to
    `client`. `calls` counts every call."""

    def __init__(self, client: object, errors: list[Exception]) -> None:
        self.client = client
        self.errors = list(errors)
        self.calls = 0
        for resource in ("messages", "embeddings"):
            if hasattr(client, resource):
                original = getattr(client, resource).create
                setattr(
                    self,
                    resource,
                    SimpleNamespace(create=self._failing(original)),
                )

    def _failing(self, original: Callable[..., object]) -> Callable[..., object]:
        def create(**request: object) -> object:
            self.calls += 1
            if self.errors:
                raise self.errors.pop(0)
            return original(**request)

        return create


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
