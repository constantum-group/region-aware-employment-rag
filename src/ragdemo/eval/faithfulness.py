"""Faithfulness: the share of the statements of an answer that its passages support.

Card RAG 5.3. The contract is ARCHITECTURE.md §2.20 Part A (made as an isolated component,
RULES.md §6, D-new-metrics-03). Ragas 0.4.4 does the method: one call splits the
answer into statements, one call gives a verdict 1 or 0 for each statement
against the joined passages. Score = supported statements / all statements.

The caller gives `create`, one Chat Completions call. This module does no API
call itself, no log, no cache and no retry. Ragas and `instructor` get a "shim":
an `openai.OpenAI` object whose `chat.completions.create` calls `create`.
"""

import math
import os
from collections.abc import Callable, Sequence
from typing import Any, NamedTuple

import openai
from openai.types.chat import ChatCompletion

# Contract rule 4 (ARCHITECTURE.md §2.20): Ragas sends usage data by default. The value must be set before the
# first import of `ragas`, so this module imports `ragas` in `faithfulness()`.
os.environ["RAGAS_DO_NOT_TRACK"] = "true"

Create = Callable[..., ChatCompletion]  # create(**request) -> ChatCompletion

# The shim never sends a request itself: each call goes to `create`. The fixed
# base URL keeps the provider detection of `instructor` on "OpenAI".
SHIM_API_KEY = "not-used"
SHIM_BASE_URL = "https://api.openai.com/v1"

# Contract rule 2 (§2.20, D-new-setup-10): no sampling parameters in a request.
REMOVED_KEYS = ("temperature", "top_p")


class FaithfulnessError(Exception):
    """An input, a reply or a result that breaks the faithfulness contract."""


class Faithfulness(NamedTuple):
    value: float | None  # None when the answer has no statement (Ragas gives NaN)


def faithfulness(
    create: Create,
    *,
    model: str,
    effort: str,
    max_tokens: int,
    question: str,
    answer: str,
    contexts: Sequence[str],
) -> Faithfulness:
    from ragas.llms import llm_factory
    from ragas.metrics.collections import Faithfulness as RagasFaithfulness

    _check_inputs(question, answer, contexts, max_tokens)
    shim = _Shim(create)
    llm = llm_factory(
        model,
        client=shim,
        max_tokens=max_tokens,
        reasoning_effort=effort,
        max_retries=0,  # contract rule 1 (§2.20): instructor does not retry
    )
    scorer = RagasFaithfulness(llm=llm)
    try:
        result = scorer.score(
            user_input=question, response=answer, retrieved_contexts=list(contexts)
        )
    except Exception as e:
        if shim.error is not None:
            # An error of `create` or of the shim: the caller gets the same
            # object, also when Ragas or instructor wrapped it.
            raise shim.error
        raise _error(f"Ragas cannot use the reply ({type(e).__name__}: {e})") from e
    return _result(result.value)


def _error(cause: str) -> FaithfulnessError:
    return FaithfulnessError(f"faithfulness: {cause}")


def _check_inputs(
    question: str, answer: str, contexts: Sequence[str], max_tokens: int
) -> None:
    for name, value in (("question", question), ("answer", answer)):
        if not isinstance(value, str) or not value.strip():
            raise _error(f"input {name} is empty or not a string")
    if isinstance(contexts, str) or not contexts:
        raise _error("input contexts is empty or not a list")
    for index, context in enumerate(contexts):
        if not isinstance(context, str) or not context.strip():
            raise _error(f"context {index} is empty or not a string")
    if (
        not isinstance(max_tokens, int)
        or isinstance(max_tokens, bool)
        or max_tokens < 1
    ):
        raise _error(f"max_tokens is {max_tokens!r}, not a positive integer")


def _result(value: Any) -> Faithfulness:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise _error(f"Ragas gave a value that is not a number: {value!r}")
    if math.isnan(value):
        return Faithfulness(None)
    if not 0 <= value <= 1:
        raise _error(f"Ragas gave the value {value!r}, not in [0, 1]")
    return Faithfulness(float(value))


class _Shim(openai.OpenAI):
    """The client form that Ragas and instructor need; each call goes to `create`.

    `instructor.from_openai` accepts only an `openai.OpenAI` object, so the shim
    is one. It replaces `chat.completions.create` before Ragas patches it.
    """

    def __init__(self, create: Create) -> None:
        super().__init__(api_key=SHIM_API_KEY, base_url=SHIM_BASE_URL, max_retries=0)
        self._outer_create = create
        self.error: Exception | None = None
        self.chat.completions.create = self._create  # type: ignore[method-assign]

    def _create(self, **request: Any) -> ChatCompletion:
        for key in REMOVED_KEYS:
            request.pop(key, None)
        try:
            reply = self._outer_create(**request)
        except Exception as e:
            self.error = e
            raise
        finish_reason = reply.choices[0].finish_reason
        if finish_reason != "stop":
            self.error = _error(
                f"the reply is not complete: finish_reason is {finish_reason!r}"
            )
            raise self.error
        return reply
