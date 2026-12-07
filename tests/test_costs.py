import json
import logging
from datetime import UTC, date, datetime

import pytest

from ragdemo.costs import CallLog, CostsError, Prices, Spend, main
from ragdemo.eval.score import load_eval_config
from ragdemo.files import read_yaml_model
from ragdemo.settings import CONFIG_DIR, PipelineConfig


@pytest.fixture
def prices_yaml():
    return """\
checked: 2026-12-02
models:
  embed-model:
    input_usd_per_million: 0.02
    output_usd_per_million: 0.0
    price_input_limit_tokens: null
    above_limit_input_usd_per_million: null
    above_limit_output_usd_per_million: null
  chat-model:
    input_usd_per_million: 0.10
    output_usd_per_million: 0.50
    price_input_limit_tokens: 100000
    above_limit_input_usd_per_million: 0.50
    above_limit_output_usd_per_million: 2.50
"""


@pytest.fixture
def prices_path(prices_yaml, tmp_path):
    path = tmp_path / "prices.yaml"
    path.write_text(prices_yaml, encoding="utf-8")
    return path


@pytest.fixture
def prices(prices_path):
    return Prices.load(prices_path)


@pytest.fixture
def log(prices, tmp_path):
    now = datetime(2026, 12, 2, 10, 0, tzinfo=UTC)
    return CallLog(prices, tmp_path / "logs" / "calls.jsonl", now=lambda: now)


def test_cost_from_price_table(prices):
    """T-costs-01: §2.7 the cost of a call is (input × input price + output × output price) / 1M."""
    assert prices.checked == date(2026, 12, 2)
    assert prices.cost("chat-model", 1200, 300) == pytest.approx(0.00027)
    assert prices.cost("embed-model", 1_000_000, 0) == pytest.approx(0.02)


def test_cost_above_limit(prices):
    """T-costs-02: §2.7 above price_input_limit_tokens the above_limit_ prices apply to the full call; an unknown model stops with CostsError."""
    assert prices.cost("chat-model", 100_000, 0) == pytest.approx(0.01)
    assert prices.cost("chat-model", 100_001, 1000) == pytest.approx(0.0525005)
    with pytest.raises(
        CostsError, match="costs: model 'other' is not in the price table"
    ):
        prices.cost("other", 1, 1)


def test_prices_file_errors(prices_yaml, tmp_path):
    """T-costs-03: §2.7 a missing price file, a missing value, or a limit without its prices stops with CostsError."""
    path = tmp_path / "prices.yaml"
    with pytest.raises(CostsError, match="costs: prices.yaml: file not found"):
        Prices.load(path)
    path.write_text(
        prices_yaml.replace("    price_input_limit_tokens: null\n", ""),
        encoding="utf-8",
    )
    with pytest.raises(CostsError, match="price_input_limit_tokens"):
        Prices.load(path)
    path.write_text(
        prices_yaml.replace(
            "above_limit_output_usd_per_million: 2.50",
            "above_limit_output_usd_per_million: null",
        ),
        encoding="utf-8",
    )
    with pytest.raises(CostsError, match="must all be set or all be null"):
        Prices.load(path)


def test_record_appends_line(log):
    """T-costs-04: card RAG 4.7 each call appends one line with timestamp, purpose, model, tokens, cost_usd, latency_ms."""
    log.record("answer", "chat-model", 1200, 300, 850)
    log.record("embed", "embed-model", 500, 0, 40)
    lines = log.path.read_text(encoding="utf-8").splitlines()
    first = json.loads(lines[0])
    assert len(lines) == 2
    assert first == {
        "timestamp": "2026-12-02T10:00:00Z",
        "purpose": "answer",
        "model": "chat-model",
        "input_tokens": 1200,
        "output_tokens": 300,
        "cost_usd": pytest.approx(0.00027),
        "latency_ms": 850,
    }


@pytest.mark.parametrize(
    ("purpose", "model", "input_tokens", "output_tokens", "latency_ms", "cause"),
    [
        ("chat", "chat-model", 1, 1, 1, "wrong call: purpose"),
        ("answer", "chat-model", -1, 1, 1, "wrong call: input_tokens"),
        ("answer", "chat-model", 1, -1, 1, "wrong call: output_tokens"),
        ("answer", "chat-model", 1, 1, -1, "wrong call: latency_ms"),
        ("answer", "other", 1, 1, 1, "not in the price table"),
    ],
)
def test_record_refuses_wrong_call(
    log, purpose, model, input_tokens, output_tokens, latency_ms, cause
):
    """T-costs-05: §2.7 a wrong purpose, a negative value or an unknown model stops with CostsError and writes nothing."""
    with pytest.raises(CostsError, match=f"costs: .*{cause}"):
        log.record(purpose, model, input_tokens, output_tokens, latency_ms)
    assert not log.path.exists()


def test_total(log):
    """T-costs-06: card RAG 4.7 the total gives the number of calls and the summed cost; no log file gives 0 calls, USD 0."""
    assert log.total() == Spend(0, 0.0)
    log.record("answer", "chat-model", 1200, 300, 850)
    log.record("judge", "chat-model", 1000, 100, 500)
    spend = log.total()
    assert spend.calls == 2
    assert spend.usd == pytest.approx(0.00027 + 0.00015)


def test_total_refuses_bad_line(log):
    """T-costs-07: §2.7 a log line that is not a correct call stops with CostsError and gives the line number."""
    log.record("answer", "chat-model", 1, 1, 1)
    with log.path.open("a", encoding="utf-8") as file:
        file.write('{"purpose": "answer"}\n')
    with pytest.raises(
        CostsError, match="costs: calls.jsonl line 2: not a correct call line"
    ):
        log.total()


def test_command(prices_path, log, tmp_path, capsys, caplog):
    """T-costs-08: card RAG 4.7 `make costs` prints the spend so far; an argument gives exit code 2; an error gives exit code 1."""
    log.record("answer", "chat-model", 1200, 300, 850)
    assert main([], prices_path=prices_path, log_path=log.path) == 0
    assert (
        capsys.readouterr().out
        == "costs: calls=1, USD 0.000270 (prices checked 2026-12-02)\n"
    )

    assert main(["--all"]) == 2
    assert "usage: uv run --locked python -m ragdemo.costs" in capsys.readouterr().err

    assert main([], prices_path=tmp_path / "missing.yaml", log_path=log.path) == 1


def test_log_writes_prices_to_startup_log(prices, tmp_path, caplog):
    """T-costs-10: RULES.md §7 each price parameter is in the startup log when a CallLog is made."""
    with caplog.at_level(logging.INFO, logger="ragdemo.costs"):
        CallLog(prices, tmp_path / "calls.jsonl")
    assert "costs: prices checked=2026-12-02" in caplog.text
    assert "costs: chat-model" in caplog.text
    assert "'above_limit_output_usd_per_million': 2.5" in caplog.text


@pytest.mark.parametrize("version", ["baseline", "fixed", "fix9a", "fix9b"])
def test_price_table_covers_pipeline_models(version):
    """T-costs-09: RULES.md §6 step 4 integration: config/prices.yaml loads and prices each model of config/<version>.yaml (also claude-sonnet-5-5 of fix9b, D-new-fixedv2-07) and the judge model of config/eval.yaml."""
    config = read_yaml_model(
        CONFIG_DIR / f"{version}.yaml", PipelineConfig, "test", ValueError
    )
    judge_model = load_eval_config().judge_model
    prices = Prices.load()
    for model in (config.embedding_model, config.answer_model, judge_model):
        assert model in prices.models
