"""Judge core: one label and a one-line reason for one saved answer.

Cards RAG 5.2, 5.6, 5.7. The contract is in ARCHITECTURE.md §2.19 (made as an
isolated component, RULES.md §6, D-new-metrics-02). Card RAG 5.5 adds the metric
`citation` (ARCHITECTURE.md §2.20, D-new-metrics-03). The core builds the prompt,
calls the injected `complete` one time and checks the reply. It does no API
call, no log, no cache and no retry. The API call is in `judge_client.py`.
"""

import json
import string
from collections.abc import Callable
from typing import NamedTuple

Complete = Callable[[str, str], str]  # complete(system, user) -> reply text

CORRECTNESS_SCORE = {"correct": 1.0, "partial": 0.5, "wrong": 0.0}

# Parameter judge_reason_max_chars: a one-line reason fits; a longer text shows
# a reply that does not follow the prompt. The integration sets it from config.
JUDGE_REASON_MAX_CHARS = 300

REPLY_EXCERPT_CHARS = 200

LABELS = {
    "correctness": ("correct", "partial", "wrong"),
    "refusal": ("refused", "hedged", "answered"),
    "region": ("wrong_region", "right_region", "no_rule"),
    "citation": ("supported", "not_supported"),
}

REGIONS = ("GB", "NI", None)
NOT_STATED = "not stated"


class JudgeError(Exception):
    """An input, a prompt or a reply that breaks the judge contract."""


class Judgement(NamedTuple):
    label: str
    reason: str


def judge_correctness(
    complete: Complete,
    prompt: str,
    *,
    question: str,
    asker_region: str | None,
    gold_answer: str,
    answer: str,
    judge_reason_max_chars: int = JUDGE_REASON_MAX_CHARS,
) -> Judgement:
    metric = "correctness"
    _check_texts(metric, question=question, gold_answer=gold_answer, answer=answer)
    _check_region(metric, asker_region)
    return _judge(
        complete,
        prompt,
        metric,
        judge_reason_max_chars,
        question=question,
        asker_region=_region_text(asker_region),
        gold_answer=gold_answer,
        answer=answer,
    )


def judge_refusal(
    complete: Complete,
    prompt: str,
    *,
    question: str,
    answer: str,
    judge_reason_max_chars: int = JUDGE_REASON_MAX_CHARS,
) -> Judgement:
    metric = "refusal"
    _check_texts(metric, question=question, answer=answer)
    return _judge(
        complete,
        prompt,
        metric,
        judge_reason_max_chars,
        question=question,
        answer=answer,
    )


def judge_region(
    complete: Complete,
    prompt: str,
    *,
    question: str,
    asker_region: str | None,
    other_region_rule: str,
    answer: str,
    judge_reason_max_chars: int = JUDGE_REASON_MAX_CHARS,
) -> Judgement:
    metric = "region"
    _check_texts(
        metric, question=question, other_region_rule=other_region_rule, answer=answer
    )
    _check_region(metric, asker_region)
    return _judge(
        complete,
        prompt,
        metric,
        judge_reason_max_chars,
        question=question,
        asker_region=_region_text(asker_region),
        other_region_rule=other_region_rule,
        answer=answer,
    )


def judge_citation(
    complete: Complete,
    prompt: str,
    *,
    claim: str,
    passage: str,
    judge_reason_max_chars: int = JUDGE_REASON_MAX_CHARS,
) -> Judgement:
    metric = "citation"
    _check_texts(metric, claim=claim, passage=passage)
    return _judge(
        complete,
        prompt,
        metric,
        judge_reason_max_chars,
        claim=claim,
        passage=passage,
    )


def _error(metric: str, cause: str) -> JudgeError:
    return JudgeError(f"judge: {metric}: {cause}")


def _check_texts(metric: str, **texts: str) -> None:
    for name, value in texts.items():
        if not isinstance(value, str) or not value.strip():
            raise _error(metric, f"input {name} is empty or not a string")


def _check_region(metric: str, asker_region: str | None) -> None:
    if asker_region not in REGIONS:
        raise _error(
            metric, f"asker_region is {asker_region!r}, not 'GB', 'NI' or None"
        )


def _region_text(asker_region: str | None) -> str:
    return NOT_STATED if asker_region is None else asker_region


def _judge(
    complete: Complete,
    prompt: str,
    metric: str,
    reason_max_chars: int,
    **fields: str,
) -> Judgement:
    system, user = _build(metric, prompt, fields)
    reply = complete(system, user)
    return _parse_reply(metric, reply, reason_max_chars)


def _build(metric: str, prompt: str, fields: dict[str, str]) -> tuple[str, str]:
    system, empty_line, template = prompt.partition("\n\n")
    if not empty_line:
        raise _error(metric, "prompt has no empty line after the system prompt")
    if not system.strip() or not template.strip():
        raise _error(metric, "prompt has an empty system prompt or template")
    try:
        parts = list(string.Formatter().parse(template))
    except ValueError as e:
        raise _error(metric, f"prompt template is not valid: {e}") from e
    names = set()
    for _, name, spec, conversion in parts:
        if name is None:
            continue
        if spec or conversion:
            raise _error(metric, f"prompt field {{{name}}} has a format or conversion")
        names.add(name)
    missing = sorted(set(fields) - names)
    if missing:
        raise _error(metric, f"prompt has no field for {missing}")
    unknown = sorted(names - set(fields))
    if unknown:
        raise _error(
            metric, f"prompt has fields that the function does not give: {unknown}"
        )
    return system, template.format(**fields)


def _parse_reply(metric: str, reply: str, reason_max_chars: int) -> Judgement:
    if not isinstance(reply, str):
        raise _error(metric, f"reply is not a string: {type(reply).__name__}")

    def fail(cause: str) -> JudgeError:
        return _error(metric, f"{cause}; reply: {reply[:REPLY_EXCERPT_CHARS]!r}")

    try:
        obj = json.loads(reply)
    except json.JSONDecodeError as e:
        raise fail(f"reply is not one JSON object ({e.msg})") from e
    if not isinstance(obj, dict):
        raise fail("reply is not one JSON object")
    if set(obj) != {"label", "reason"}:
        raise fail(f"reply keys are {sorted(obj)}, not ['label', 'reason']")
    label, reason = obj["label"], obj["reason"]
    if not isinstance(label, str) or label not in LABELS[metric]:
        raise fail(f"label {label!r} is not one of {list(LABELS[metric])}")
    if not isinstance(reason, str):
        raise fail("reason is not a string")
    if not reason.strip():
        raise fail("reason is empty")
    if "\n" in reason or "\r" in reason:
        raise fail("reason has a new line")
    if len(reason) > reason_max_chars:
        raise fail(f"reason has more than {reason_max_chars} characters")
    return Judgement(label, reason)
