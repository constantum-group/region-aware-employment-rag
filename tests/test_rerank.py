import json

import pytest
from fake_clients import FakeAnthropic, reversed_ranking

from ragdemo.costs import CallLog, Prices
from ragdemo.index.embed import Hit
from ragdemo.retrieve.rerank import Reranker, RerankError
from ragdemo.settings import load_config

HITS = [
    Hit(
        f"https://example/{n}#chunk-000",
        f"https://example/{n}",
        f"Passage {n}.",
        0.5,
        None,
    )
    for n in range(5)
]


@pytest.fixture
def call_log(tmp_path):
    return CallLog(Prices.load(), tmp_path / "calls.jsonl")


def test_rerank_keeps_the_best(call_log):
    """T-fix3b-01: card RAG 7.4 "rerank the fused top-20; keep top-4", D-new-libraries-03: one call to the rerank model with the numbered passages and a JSON schema; the hits in its order, the first `count`; the call in the call log with the purpose rerank."""
    client = FakeAnthropic(structured=reversed_ranking)
    hits, calls = Reranker(client, load_config("fix3b"), call_log).rerank(
        "Question?", HITS, 4
    )
    assert [hit.text for hit in hits] == [
        "Passage 4.",
        "Passage 3.",
        "Passage 2.",
        "Passage 1.",
    ]
    request = client.requests[0]
    assert request["model"] == "claude-haiku-5-5"
    assert request["output_config"]["effort"] == "medium"
    assert request["output_config"]["format"]["type"] == "json_schema"
    assert "[1] Passage 0." in request["messages"][0]["content"]
    assert "[5] Passage 4." in request["messages"][0]["content"]
    assert "Question: Question?" in request["messages"][0]["content"]
    assert [call.purpose for call in calls] == ["rerank"]
    assert [
        json.loads(line)["purpose"]
        for line in call_log.path.read_text("utf-8").splitlines()
    ] == ["rerank"]


@pytest.mark.parametrize(
    "reply",
    [
        json.dumps({"ranking": [1, 2, 3, 4]}),
        json.dumps({"ranking": [1, 2, 3, 4, 4]}),
        json.dumps({"ranking": [1, 2, 3, 4, 6]}),
        json.dumps({"ranking": [1, 2, 3, 4, "5"]}),
        json.dumps({"ranking": [1, 2, 3, 4, 5.0]}),
        json.dumps({"ranking": "1,2,3,4,5"}),
        json.dumps({"order": [1, 2, 3, 4, 5]}),
        "not JSON",
    ],
)
def test_wrong_ranking_fails(call_log, reply):
    """T-fix3b-02: RULES.md §7 (no silent fallback), D-new-fixes-04: a ranking that does not give each passage number exactly one time stops with RerankError; the paid call is in the call log before the error."""
    client = FakeAnthropic(structured=lambda request: reply)
    with pytest.raises(RerankError, match="rerank: "):
        Reranker(client, load_config("fix3b"), call_log).rerank("Question?", HITS, 4)
    assert len(call_log.path.read_text("utf-8").splitlines()) == 1


def test_incomplete_ranking_fails(call_log):
    """T-fix3b-03: §2.33, D-new-setup-10: a reply that stops at the token limit stops with RerankError."""
    client = FakeAnthropic(stop_reason="max_tokens", structured=reversed_ranking)
    with pytest.raises(
        RerankError, match="rerank: the ranking stopped with 'max_tokens'"
    ):
        Reranker(client, load_config("fix3b"), call_log).rerank("Question?", HITS, 4)


def test_no_candidates_no_call(call_log):
    """T-fix3b-04: §2.33: no candidate (for example no chunk in the region) gives no hit and no call."""
    client = FakeAnthropic(structured=reversed_ranking)
    assert Reranker(client, load_config("fix3b"), call_log).rerank(
        "Question?", [], 4
    ) == ([], [])
    assert client.requests == []


def test_config_without_rerank_model(call_log):
    """T-fix3b-05: §2.33: a reranker for a config with no rerank model stops with RerankError."""
    with pytest.raises(RerankError, match="rerank: the config has no rerank_model"):
        Reranker(FakeAnthropic(), load_config("fix3a"), call_log)
