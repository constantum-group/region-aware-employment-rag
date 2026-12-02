import json

import pytest
from fake_clients import FakeAnthropic
from test_retrieve import dev_questions

from ragdemo.contract import REFUSAL_TEXT
from ragdemo.costs import CallLog, Prices
from ragdemo.generate.baseline import BaselineGenerator, GenerateError, Prompt
from ragdemo.index.chunk import Chunk
from ragdemo.index.embed import Embedder, VectorIndex
from ragdemo.retrieve.vector import VectorRetriever
from ragdemo.settings import Settings, load, load_config

CHUNKS = ["Workers get a 20-minute break.", "Young workers get 30 minutes."]


@pytest.fixture
def call_log(tmp_path):
    return CallLog(Prices.load(), tmp_path / "calls.jsonl")


def test_request_has_the_baseline_settings(call_log):
    """T-generate-01: card RAG 4.5, D-new-setup-10: one request with answer_model,
    answer_max_tokens and answer_effort from the config and no temperature; the
    system prompt is "You are a helpful HR assistant."; the user message has each
    chunk, the question and "Answer the question."; one 'answer' call log line;
    the result is the text block (a thinking block is not used)."""
    config = load_config("baseline")
    client = FakeAnthropic()
    generated = BaselineGenerator(client, config, call_log).generate(
        "How long is my break?", CHUNKS
    )
    (request,) = client.requests
    assert request["model"] == config.answer_model == "claude-haiku-5-5"
    assert request["max_tokens"] == config.answer_max_tokens
    assert request["output_config"] == {"effort": config.answer_effort}
    assert "temperature" not in request
    assert request["system"] == "You are a helpful HR assistant."
    (message,) = request["messages"]
    assert message["role"] == "user"
    assert all(
        part in message["content"] for part in [*CHUNKS, "How long is my break?"]
    )
    assert message["content"].endswith("Answer the question.")
    assert generated.text == "You get a 20-minute break."
    (line,) = [
        json.loads(text) for text in call_log.path.read_text("utf-8").splitlines()
    ]
    assert (line["purpose"], line["input_tokens"], line["output_tokens"]) == (
        "answer",
        1000,
        50,
    )
    assert generated.calls[0].cost_usd == line["cost_usd"]


@pytest.mark.parametrize("stop_reason", ["max_tokens", "refusal"])
def test_incomplete_answer_fails_after_it_is_logged(call_log, stop_reason):
    """T-generate-02: D-new-setup-10: an answer that stops at the token limit (or
    for another reason than 'end_turn') raises GenerateError; the paid call is in
    the call log."""
    client = FakeAnthropic(stop_reason=stop_reason)
    with pytest.raises(GenerateError, match=stop_reason):
        BaselineGenerator(client, load_config("baseline"), call_log).generate(
            "Q?", CHUNKS
        )
    assert len(call_log.path.read_text("utf-8").splitlines()) == 1


def test_baseline_prompt_is_honest(tmp_path):
    """T-generate-03: card RAG 4.5, R-16: the baseline prompt has no citation and
    no refusal instruction; a prompt file without a system paragraph or without
    {context} and {question} raises GenerateError."""
    prompt = Prompt.read(BaselineGenerator.PROMPT)
    text = prompt.system + prompt.template
    assert REFUSAL_TEXT not in text and "cite" not in text.lower() and "[1]" not in text
    for wrong in ["Only one paragraph {context} {question}", "System.\n\nNo fields."]:
        path = tmp_path / "wrong.txt"
        path.write_text(wrong, encoding="utf-8")
        with pytest.raises(GenerateError, match="wrong.txt"):
            Prompt.read(path)


def test_empty_answer_fails(call_log):
    """T-generate-04: ARCHITECTURE.md §2.2: an answer with no text raises
    GenerateError (the contract needs a text that is not empty)."""
    with pytest.raises(GenerateError, match="no text"):
        BaselineGenerator(
            FakeAnthropic(text=" "), load_config("baseline"), call_log
        ).generate("Q?", CHUNKS)


def test_client_has_no_retry_and_a_named_timeout(call_log):
    """T-generate-05: RULES.md §7, D-new-libraries-06: the Anthropic client has
    max_retries 0 and the timeout api_timeout_seconds of the config."""
    config = load_config("baseline")
    settings = Settings(
        "baseline", None, config, "sk-test-openai", "sk-ant-test-not-a-real-key"
    )
    generator = BaselineGenerator.connect(settings, call_log)
    assert generator.client.max_retries == 0
    assert generator.client.timeout == config.api_timeout_seconds


@pytest.mark.model
def test_answers_for_three_dev_questions():
    """T-generate-06 (model): card RAG 4.5 "Done when": generate(question, chunks)
    returns text for 3 dev questions, with the 4 chunks of the baseline retrieval."""
    settings = load("baseline")
    log = CallLog(Prices.load())
    index = VectorIndex.load(Chunk.FOLDER / "baseline", settings.config.embedding_model)
    retriever = VectorRetriever(index, Embedder.connect(settings, log))
    generator = BaselineGenerator.connect(settings, log)
    for question in dev_questions(3):
        chunks = [
            hit.text for hit in retriever.retrieve(question, settings.config.top_k).hits
        ]
        generated = generator.generate(question, chunks)
        assert generated.text.strip()
        assert [call.purpose for call in generated.calls] == ["answer"]
