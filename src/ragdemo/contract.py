"""The contract of `answer()`: its inputs, its result and its errors.

Each pipeline version (`ragdemo.pipeline.answer`, card RAG 4.6) and each user of
`answer()` (the eval runner, card RAG 5.1; the app, card RAG 9.1) use this module,
so they agree on one contract. The contract is in ARCHITECTURE.md §2.2
(D-new-eval-01). `check_answer_function` is the contract check that each
implementation must pass; `tests/test_answer_contract.py` runs it.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ragdemo.files import REPO_ROOT, problems
from ragdemo.ingest.raw import REGIONS

# Brief §1 and PLAN.md R-02: the exact text of a refusal.
REFUSAL_TEXT = "This isn't covered by these documents."
CONFIG_DIR = REPO_ROOT / "config"
DEFAULT_VERSION = "fixed"
# Two questions for the contract check. They are not test-set text: the test set
# is frozen, and no pipeline runs on it before card RAG 6.x.
CHECK_ANSWERABLE = (
    "I work in a shop in Leeds. How long is the rest break for a 7-hour working day?"
)
CHECK_UNANSWERABLE = "What is the minimum wage in France for a shop worker?"

# answer(question, asker_region, version) -> dict
AnswerFunction = Callable[[str, str | None, str], dict[str, Any]]
# answer_stream(question, asker_region, version) -> events (ARCHITECTURE.md §2.37);
# the app and the eval runner use it.
StreamFunction = Callable[[str, str | None, str], Iterator[dict[str, Any]]]


class AnswerInputError(ValueError):
    """An input of `answer()` is wrong. `answer()` raises it before any API call.
    The text starts with `pipeline: `, the module of the caller."""


class ContractError(Exception):
    """A result or an implementation of `answer()` does not agree with the
    contract. The text starts with `contract: ` and gives each problem."""


class Source(BaseModel):
    """One retrieved passage that the answer model got."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    url: str = Field(min_length=1)
    section: str
    text: str = Field(min_length=1)


class AnswerResult(BaseModel):
    """The result of one `answer()` call (ARCHITECTURE.md §2.2)."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    answer: str = Field(min_length=1)
    sources: list[Source]
    cited: list[str]
    refused: bool
    tokens: int = Field(ge=0)
    cost_usd: float = Field(ge=0, allow_inf_nan=False)
    latency_ms: int = Field(ge=0)


RESULT_KEYS = tuple(AnswerResult.model_fields)


def check_answer_inputs(
    question: object,
    asker_region: object,
    version: object,
    *,
    config_dir: Path = CONFIG_DIR,
) -> None:
    """Raise `AnswerInputError` when an input of `answer()` is wrong.

    Each version calls this first, before it reads a setting or calls an API.
    """
    if not isinstance(question, str) or not question.strip():
        raise AnswerInputError("pipeline: question must be a text that is not empty")
    if asker_region is not None and asker_region not in REGIONS:
        raise AnswerInputError(
            f"pipeline: asker_region must be 'GB', 'NI' or None, not {asker_region!r}"
        )
    if not isinstance(version, str) or not version:
        raise AnswerInputError("pipeline: version must be a text that is not empty")
    path = config_dir / f"{version}.yaml"
    if "/" in version or "\\" in version or not path.is_file():
        raise AnswerInputError(
            f"pipeline: no config for version {version!r} (config/{version}.yaml)"
        )


def check_result(result: object) -> AnswerResult:
    """Return the checked result of one `answer()` call, or raise `ContractError`
    that gives each problem."""
    if not isinstance(result, dict):
        raise ContractError(
            f"contract: the result must be a dict, not {type(result).__name__}"
        )
    keys = set(result)
    if keys != set(RESULT_KEYS):
        missing = sorted(set(RESULT_KEYS) - keys)
        extra = sorted(keys - set(RESULT_KEYS))
        raise ContractError(
            f"contract: the result keys are wrong: missing {missing}, extra {extra}"
        )
    try:
        checked = AnswerResult.model_validate(result)
    except ValidationError as cause:
        raise ContractError(f"contract: {problems(cause)}") from cause
    found = _rule_problems(checked)
    if found:
        raise ContractError("contract: " + "; ".join(found))
    return checked


def _rule_problems(result: AnswerResult) -> list[str]:
    found: list[str] = []
    if result.refused != (result.answer == REFUSAL_TEXT):
        found.append(f"refused must be true exactly when answer is {REFUSAL_TEXT!r}")
    if result.refused and result.cited:
        found.append("cited: a refused answer must have no cited URL")
    if len(set(result.cited)) != len(result.cited):
        found.append("cited: a URL must not be two times in the list")
    if any(not url for url in result.cited):
        found.append("cited: a URL must not be empty")
    for number, source in enumerate(result.sources):
        if source.section and not source.section.startswith(source.url + "#"):
            found.append(
                f"sources.{number}.section must be '' or '<url>#<anchor>' "
                "with the url of the same source"
            )
    return found


# The wrong inputs of the contract check: (changed inputs, start of the error text).
WRONG_INPUTS: tuple[tuple[dict[str, object], str], ...] = (
    ({"question": ""}, "pipeline: question must be a text"),
    ({"question": "  \n"}, "pipeline: question must be a text"),
    ({"question": None}, "pipeline: question must be a text"),
    ({"asker_region": "UK"}, "pipeline: asker_region must be"),
    ({"asker_region": "gb"}, "pipeline: asker_region must be"),
    ({"version": "fix9"}, "pipeline: no config for version"),
    ({"version": "../x"}, "pipeline: no config for version"),
    ({"version": ""}, "pipeline: version must be a text"),
)


def check_answer_function(answer: Callable[..., Any], version: str) -> int:
    """The contract check of one implementation of `answer()` for one version.

    It checks the signature, calls `answer()` 5 times (each region, the defaults,
    an unanswerable question) and checks each result, then checks that each wrong
    input of `WRONG_INPUTS` raises `AnswerInputError`. It returns the number of
    calls that gave a result. A problem raises `ContractError`. The versions
    `version` and `fixed` must exist, and `fix9` must not exist.
    """
    _check_signature(answer)
    calls = [
        ((CHECK_ANSWERABLE, "GB", version), {}),
        ((CHECK_ANSWERABLE, "NI", version), {}),
        ((CHECK_ANSWERABLE, None, version), {}),
        ((CHECK_ANSWERABLE,), {}),
        ((CHECK_UNANSWERABLE,), {"asker_region": "GB", "version": version}),
    ]
    for arguments, keywords in calls:
        try:
            check_result(answer(*arguments, **keywords))
        except ContractError as cause:
            raise ContractError(f"{cause} (call {arguments[1:]}{keywords})") from cause
    for changes, start in WRONG_INPUTS:
        inputs: dict[str, object] = {
            "question": CHECK_ANSWERABLE,
            "asker_region": "GB",
            "version": version,
        }
        inputs.update(changes)
        try:
            answer(**inputs)
        except AnswerInputError as problem:
            if not str(problem).startswith(start):
                raise ContractError(
                    f"contract: input {changes}: the error text must start with "
                    f"{start!r}, not {str(problem)!r}"
                ) from problem
        else:
            raise ContractError(f"contract: input {changes}: no AnswerInputError")
    return len(calls)


def _check_signature(answer: Callable[..., Any]) -> None:
    parameters = list(inspect.signature(answer).parameters.values())
    found = [(p.name, p.default) for p in parameters]
    expected = [
        ("question", inspect.Parameter.empty),
        ("asker_region", None),
        ("version", DEFAULT_VERSION),
    ]
    if found != expected:
        raise ContractError(
            "contract: the signature must be answer(question, asker_region=None, "
            f"version={DEFAULT_VERSION!r}), not {found}"
        )
