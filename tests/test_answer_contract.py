"""The contract test of `answer()` (ARCHITECTURE.md §2.2, D-new-eval-01).

Each implementation of `answer()` must pass `check_answer_function`. The fake
pipeline passes it at the unit level. The real pipeline (card RAG 4.6) passes it at
the model level (`uv run --locked python tools/check.py model`), because it calls
the APIs.
"""

from __future__ import annotations

import importlib
import importlib.util
import math

import pytest
from fake_pipeline import REFUSE_MARKER, FakePipeline

from ragdemo.contract import (
    CHECK_UNANSWERABLE,
    REFUSAL_TEXT,
    RESULT_KEYS,
    AnswerInputError,
    ContractError,
    check_answer_function,
    check_answer_inputs,
    check_result,
)

# Brief §5.3: the keys of the result.
BRIEF_KEYS = {
    "answer",
    "sources",
    "cited",
    "refused",
    "tokens",
    "cost_usd",
    "latency_ms",
}


@pytest.fixture
def config_dir(tmp_path):
    """A config folder with only `baseline.yaml` and `fixed.yaml`."""
    for name in ("baseline", "fixed"):
        (tmp_path / f"{name}.yaml").write_text("top_k: 4\n", encoding="utf-8")
    return tmp_path


def test_fake_pipeline_meets_the_contract(config_dir):
    """T-contract-01: answer() contract (ARCHITECTURE.md §2.2): the fake pipeline
    passes check_answer_function (signature, each region, the defaults, an
    unanswerable question, each wrong input); a wrong input raises
    AnswerInputError before any work (no call is recorded); a refusal has the
    exact text and no citation."""
    fake = FakePipeline(config_dir)
    assert check_answer_function(fake, "baseline") == 5
    assert len(fake.calls) == 5
    assert fake.calls[3][1:] == (None, "fixed")
    refusal = check_result(fake(f"{CHECK_UNANSWERABLE} {REFUSE_MARKER}"))
    assert refusal.refused and refusal.answer == REFUSAL_TEXT and not refusal.cited


@pytest.mark.model
def test_real_pipeline_meets_the_contract():
    """T-contract-02: answer() contract (ARCHITECTURE.md §2.2), card RAG 4.6: the
    real answer() passes check_answer_function for the baseline and for the
    fixed version. Real API calls (10 answers)."""
    if importlib.util.find_spec("ragdemo.pipeline") is None:
        pytest.skip("src/ragdemo/pipeline.py does not exist yet (card RAG 4.6)")
    pipeline = importlib.import_module("ragdemo.pipeline")
    for version in ("baseline", "fixed"):
        assert check_answer_function(pipeline.answer, version) == 5


def good_result(**changes):
    result = {
        "answer": "You get a 20-minute break [1].",
        "sources": [
            {
                "url": "https://www.gov.uk/rest-breaks-work",
                "section": "https://www.gov.uk/rest-breaks-work#rest-breaks-at-work",
                "text": "Workers have the right to one uninterrupted 20 minute break.",
            }
        ],
        "cited": ["https://www.gov.uk/rest-breaks-work"],
        "refused": False,
        "tokens": 900,
        "cost_usd": 0.0002,
        "latency_ms": 850,
    }
    result.update(changes)
    return result


def test_correct_results_pass():
    """T-contract-03: answer() contract: the result keys are the 7 keys of brief
    §5.3; a result with the correct types passes; a refusal with the exact text,
    no citation and no source passes; a baseline source with section '' passes;
    an int cost passes."""
    assert set(RESULT_KEYS) == BRIEF_KEYS
    checked = check_result(good_result())
    assert checked.sources[0].url == "https://www.gov.uk/rest-breaks-work"
    check_result(good_result(answer=REFUSAL_TEXT, refused=True, cited=[], sources=[]))
    source = {"url": "https://www.gov.uk/x", "section": "", "text": "Text."}
    check_result(good_result(sources=[source], cited=[], cost_usd=0))


@pytest.mark.parametrize(
    ("result", "message"),
    [
        pytest.param(["answer"], "must be a dict", id="not-dict"),
        pytest.param(
            {k: v for k, v in good_result().items() if k != "tokens"},
            "missing \\['tokens'\\]",
            id="missing-key",
        ),
        pytest.param(good_result(score=1), "extra \\['score'\\]", id="extra-key"),
        pytest.param(good_result(answer=""), "answer", id="empty-answer"),
        pytest.param(good_result(tokens=True), "tokens", id="bool-tokens"),
        pytest.param(good_result(tokens="900"), "tokens", id="text-tokens"),
        pytest.param(good_result(cost_usd=-0.1), "cost_usd", id="negative-cost"),
        pytest.param(good_result(cost_usd=math.inf), "cost_usd", id="inf-cost"),
        pytest.param(good_result(cost_usd=math.nan), "cost_usd", id="nan-cost"),
        pytest.param(good_result(latency_ms=1.5), "latency_ms", id="float-latency"),
        pytest.param(good_result(refused=1), "refused", id="int-refused"),
        pytest.param(good_result(cited="https://x"), "cited", id="cited-text"),
        pytest.param(good_result(cited=("https://x",)), "cited", id="cited-tuple"),
        pytest.param(
            good_result(sources=[{"url": "https://x", "text": "T"}]),
            "section",
            id="source-missing-key",
        ),
        pytest.param(
            good_result(sources=[{"url": "https://x", "section": "", "text": ""}]),
            "text",
            id="source-empty-text",
        ),
        pytest.param(
            good_result(
                sources=[{"url": "https://a", "section": "https://b#c", "text": "T"}]
            ),
            "'<url>#<anchor>'",
            id="section-other-url",
        ),
        pytest.param(
            good_result(answer=REFUSAL_TEXT), "exactly when answer", id="not-flagged"
        ),
        pytest.param(good_result(refused=True), "exactly when", id="flag-no-text"),
        pytest.param(
            good_result(answer=REFUSAL_TEXT, refused=True),
            "no cited URL",
            id="refusal-cites",
        ),
        pytest.param(
            good_result(cited=["https://x", "https://x"]), "two times", id="dup-cited"
        ),
        pytest.param(good_result(cited=[""]), "must not be empty", id="empty-cited"),
    ],
)
def test_wrong_results_are_refused(result, message):
    """T-contract-04: answer() contract: a result that is not a dict, has a missing
    or extra key, a wrong type (strict: no bool for int, no text for int, no tuple
    for list), a negative, infinite or NaN number, a source with a missing key or
    empty text, a section that is not '<url>#<anchor>' of its own url, a refusal
    flag that does not agree with the exact refusal text, a refusal with
    citations, or a repeated or empty cited URL raises ContractError with the
    cause; the text does not name a wrong place ("config")."""
    with pytest.raises(ContractError, match=message) as problem:
        check_result(result)
    assert str(problem.value).startswith("contract: ")
    assert "config" not in str(problem.value)


def test_input_check_uses_the_config_folder(tmp_path):
    """T-contract-05: answer() contract: a version is correct only when
    config/<version>.yaml exists in the config folder; a region is 'GB', 'NI' or
    None."""
    (tmp_path / "fix1.yaml").write_text("top_k: 4\n", encoding="utf-8")
    check_answer_inputs("Question?", "NI", "fix1", config_dir=tmp_path)
    check_answer_inputs("Question?", None, "fix1", config_dir=tmp_path)
    with pytest.raises(AnswerInputError, match="no config for version 'baseline'"):
        check_answer_inputs("Question?", "GB", "baseline", config_dir=tmp_path)


def make_wrong_implementations(config_dir):
    def wrong_default(question, asker_region=None, version="baseline"):
        raise AssertionError("not called")

    def no_input_check(question, asker_region=None, version="fixed"):
        if question == "" or asker_region == "UK":
            raise AnswerInputError("pipeline: question must be a text")
        return good_result()

    def wrong_result(question, asker_region=None, version="fixed"):
        check_answer_inputs(question, asker_region, version, config_dir=config_dir)
        return good_result(answer=REFUSAL_TEXT)

    return {
        "signature must be": wrong_default,
        "no AnswerInputError": no_input_check,
        "exactly when answer": wrong_result,
    }


def test_contract_check_finds_wrong_implementations(config_dir):
    """T-contract-06: answer() contract: check_answer_function raises
    ContractError for an implementation with a different default version, for
    one that does not refuse each wrong input, and for one that gives a wrong
    result."""
    for message, answer in make_wrong_implementations(config_dir).items():
        with pytest.raises(ContractError, match=message):
            check_answer_function(answer, "baseline")
