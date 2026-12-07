import json
import time

import pytest
from fake_clients import FakeAnthropic

from ragdemo.contract import REFUSAL_TEXT
from ragdemo.costs import CallLog, Prices
from ragdemo.eval.citations import parse_citations
from ragdemo.files import REPO_ROOT
from ragdemo.generate.baseline import BaselineGenerator, Generated, GenerateError
from ragdemo.generate.grounded import (
    GroundedGenerator,
    GroundedV2Generator,
    GroundedV3Generator,
    GroundedV4Generator,
)
from ragdemo.settings import load, load_config

CHUNKS = [
    "[GB] Rest breaks\n\nA 20-minute break.",
    "[NI] Rest breaks\n\nThe same break.",
    "[GB] Pay\n\nPay text.",
]


@pytest.fixture
def call_log(tmp_path):
    return CallLog(Prices.load(), tmp_path / "calls.jsonl")


def generate(call_log, reply, chunks=CHUNKS, stop_reason="end_turn"):
    client = FakeAnthropic(stop_reason=stop_reason, structured=lambda request: reply)
    generated = GroundedGenerator(client, load_config("fix4"), call_log).generate(
        "How long is my break?", chunks
    )
    return generated, client.requests[0]


def reply(answer, refused=False):
    return json.dumps({"answer": answer, "refused": refused})


def test_request_and_markers(call_log):
    """T-fix4-01: card RAG 7.5 "answer only from the numbered sources; cite every claim", handover 27 §3: the sources are numbered [1] to [n] in the prompt with the rules of prompts/fixed.txt and a JSON schema; the markers [n] and [n, m] give the source numbers in the order of their first use, each one time."""
    generated, request = generate(
        call_log,
        reply(
            "In GB you get 20 minutes [1]. NI is the same [2, 1].\n- Pay depends on the contract [3]"
        ),
    )
    assert (
        generated.text
        == "In GB you get 20 minutes [1]. NI is the same [2, 1].\n- Pay depends on the contract [3]"
    )
    assert generated.markers == (1, 2, 3)
    content = request["messages"][0]["content"]
    assert "[1] [GB] Rest breaks" in content and "[3] [GB] Pay" in content
    assert "Question: How long is my break?" in content
    assert REFUSAL_TEXT in content
    assert "before the full stop" in content
    assert "Say which region your answer applies to" in content
    assert request["output_config"] == {
        "effort": "medium",
        "format": {"type": "json_schema", "schema": GroundedGenerator.SCHEMA},
    }
    assert [call.purpose for call in generated.calls] == ["answer"]


def test_refusal(call_log):
    """T-fix4-02: card RAG 7.5 and ARCHITECTURE.md §2.2: the exact refusal sentence with refused true gives the refusal and no marker."""
    generated, _ = generate(call_log, reply(REFUSAL_TEXT, True))
    assert (generated.text, generated.markers) == (REFUSAL_TEXT, ())


@pytest.mark.parametrize(
    ("text", "cause"),
    [
        (
            reply("This isn't covered by these documents", True),
            "'refused' is True, but the answer is not the refusal text",
        ),
        (
            reply(REFUSAL_TEXT, False),
            "'refused' is False, but the answer is the refusal text",
        ),
        (
            reply("You get 20 minutes [4]."),
            "the answer cites source 4, but there are 3 sources",
        ),
        (
            reply("You get 20 minutes [0]."),
            "the answer cites source 0, but there are 3 sources",
        ),
        ("You get 20 minutes [1].", "the reply is not the JSON answer"),
        (json.dumps({"answer": "Text [1]."}), "the reply is not the JSON answer"),
        (
            json.dumps({"answer": 5, "refused": False}),
            "the reply needs a text 'answer'",
        ),
        (
            json.dumps({"answer": "Text", "refused": "no"}),
            "the reply needs a text 'answer'",
        ),
        (reply("   "), "the answer has no text"),
    ],
)
def test_wrong_reply_fails(call_log, text, cause):
    """T-fix4-03: RULES.md §7 and D-new-fix4-01 (option A, PROPOSED): a reply that is not the JSON answer, a refused value that does not agree with the exact refusal text, or a citation of a source that does not exist stops with GenerateError; the paid call is in the call log."""
    with pytest.raises(GenerateError, match="generate: " + cause.replace("[", r"\[")):
        generate(call_log, text)
    assert len(call_log.path.read_text("utf-8").splitlines()) == 1


def test_incomplete_reply_fails(call_log):
    """T-fix4-04: §2.34 and D-new-setup-10: a reply that stops at the token limit stops with GenerateError."""
    with pytest.raises(
        GenerateError, match="generate: the answer stopped with 'max_tokens'"
    ):
        generate(call_log, reply("Text [1]."), stop_reason="max_tokens")


@pytest.mark.parametrize(
    ("answer", "markers"),
    [
        ("No citation.", ()),
        ("A [2]. B [1,2]. C [3 , 1].", (2, 1, 3)),
        ("[GB] is not a citation [1].", (1,)),
        ("A [12]. B [1][2].", (12, 1, 2)),
    ],
)
def test_markers(answer, markers):
    """T-fix4-05: handover 27 §3 citation form: `[n]` or `[n, m]`; the numbers in the order of the first marker, each one time; a region tag such as [GB] is not a marker."""
    assert GroundedGenerator.markers(answer) == markers


@pytest.mark.parametrize(
    "answer",
    [
        "In GB you get 20 minutes [2]. NI is the same [1, 2].\n- Pay depends on the contract [3]",
        "A [3]. B [3]. C [1].",
        "[GB] One rule [2].",
    ],
)
def test_cited_agrees_with_the_citation_score(answer):
    """T-fix4-09: handover 27 §3 ("a difference stops the score") and ARCHITECTURE.md §2.20 Part B: the `cited` list that fix4 makes from its markers is the list that `parse_citations` of the citation score expects, also when two sources have the same URL."""
    urls = ["https://a", "https://b", "https://a"]
    cited = list(
        dict.fromkeys(urls[number - 1] for number in GroundedGenerator.markers(answer))
    )
    citations = parse_citations(answer, urls, cited)
    assert [citation.url for citation in citations if citation.number] != []


def test_grounded_v2_prompt(call_log):
    """T-fixedv1-01: D-new-fixedv1-01 and eval/ablation.md §6: the prompt of fix5 ("grounded-v2") has each line of prompts/fixed.txt in the same order, plus the rule "one fact in each sentence" (cause B) and the rule "keep the conditions and exceptions of a rule" (cause C); the request and the reply check are those of fix4."""
    fixed = (REPO_ROOT / "prompts" / "fixed.txt").read_text("utf-8").splitlines()
    v2 = (REPO_ROOT / "prompts" / "grounded-v2.txt").read_text("utf-8").splitlines()
    added = [line for line in v2 if line not in fixed]
    assert [line for line in v2 if line in fixed] == fixed
    assert len(added) == 2
    assert added[0].startswith("- Give one fact in each sentence")
    assert added[1].startswith("- When a source gives a condition, an exception")
    client = FakeAnthropic(structured=lambda request: reply("Twenty minutes [2]."))
    generated = GroundedV2Generator(client, load_config("fix5"), call_log).generate(
        "How long is my break?", CHUNKS
    )
    content = client.requests[0]["messages"][0]["content"]
    assert "Give one fact in each sentence" in content and REFUSAL_TEXT in content
    assert client.requests[0]["output_config"]["format"]["schema"] == (
        GroundedGenerator.SCHEMA
    )
    assert generated.markers == (2,)
    with pytest.raises(GenerateError, match="cites source 4"):
        GroundedV2Generator(
            FakeAnthropic(structured=lambda request: reply("Text [4].")),
            load_config("fix5"),
            call_log,
        ).generate("How long is my break?", CHUNKS)


def test_grounded_v3_prompt(call_log):
    """T-fixedv1-05: D-new-fixedv1-12 and eval/ablation.md §2.8: the prompt of fix7 ("grounded-v3") has each line of prompts/grounded-v2.txt in the same order, plus one rule for complete answers after the rule on conditions; the request and the reply check are those of fix4."""
    v2 = (REPO_ROOT / "prompts" / "grounded-v2.txt").read_text("utf-8").splitlines()
    v3 = (REPO_ROOT / "prompts" / "grounded-v3.txt").read_text("utf-8").splitlines()
    added = [line for line in v3 if line not in v2]
    assert [line for line in v3 if line in v2] == v2
    assert len(added) == 1
    assert added[0].startswith("- Give each part of the answer that the sources give")
    assert v3[v3.index(added[0]) - 1].startswith("- When a source gives a condition")
    client = FakeAnthropic(structured=lambda request: reply("Twenty minutes [2]."))
    generated = GroundedV3Generator(client, load_config("fix7"), call_log).generate(
        "How long is my break?", CHUNKS
    )
    content = client.requests[0]["messages"][0]["content"]
    assert "Do not stop after the first rule" in content and REFUSAL_TEXT in content
    assert client.requests[0]["output_config"]["format"]["schema"] == (
        GroundedGenerator.SCHEMA
    )
    assert generated.markers == (2,)


def v4_reply(answer):
    return json.dumps({"answer": answer})


def reply_of_schema(request):
    """A grounded reply with the keys of the JSON schema of the request."""
    if "refused" in request["output_config"]["format"]["schema"]["properties"]:
        return reply("A [1].")
    return v4_reply("A [1].")


def test_grounded_v4_prompt_and_schema(call_log):
    """T-fixedv2-02: D-new-fixedv2-07 item B (ARCHITECTURE.md §2.38): the prompt of fix9 ("grounded-v4") has each line of prompts/grounded-v3.txt in the same order, except the two `refused` rules, which one rule replaces at the same place: the exact refusal sentence with no other text; no line names "refused"; the request has the JSON schema with only the key `answer`."""
    v3 = (REPO_ROOT / "prompts" / "grounded-v3.txt").read_text("utf-8").splitlines()
    v4 = (REPO_ROOT / "prompts" / "grounded-v4.txt").read_text("utf-8").splitlines()
    removed = [line for line in v3 if line not in v4]
    added = [line for line in v4 if line not in v3]
    assert len(removed) == 2 and all('"refused"' in line for line in removed)
    rule = (
        "- If the sources do not contain the answer, give exactly this answer, "
        "with no other text: This isn't covered by these documents."
    )
    assert added == [rule]
    assert v4.index(added[0]) == v3.index(removed[0])
    assert [line for line in v4 if line in v3] == [
        line for line in v3 if line not in removed
    ]
    assert not any("refused" in line for line in v4)
    client = FakeAnthropic(structured=lambda request: v4_reply("Twenty minutes [2]."))
    generated = GroundedV4Generator(client, load_config("fix9a"), call_log).generate(
        "How long is my break?", CHUNKS
    )
    assert client.requests[0]["output_config"]["format"]["schema"] == {
        "type": "object",
        "properties": {"answer": {"type": "string"}},
        "required": ["answer"],
        "additionalProperties": False,
    }
    assert (generated.text, generated.markers) == ("Twenty minutes [2].", (2,))


def test_thinking_setting_in_the_request(call_log):
    """T-fix9-03: card RAG 12.5 "the generator and the stream send the thinking setting from the config" (ARCHITECTURE.md §2.38): fix9a sends `thinking` {"type": "disabled"} with claude-haiku-5-5, fix9b {"type": "between_tools"} with claude-sonnet-5-5, both with effort "medium"; fixed and baseline send no `thinking` field (their requests do not change); the streamed request of fix9a is its request plus stream=True."""
    requests = {}
    for version, generator_class in (
        ("fix9a", GroundedV4Generator),
        ("fix9b", GroundedV4Generator),
        ("fixed", GroundedV3Generator),
        ("baseline", BaselineGenerator),
    ):
        client = FakeAnthropic(structured=reply_of_schema)
        generator = generator_class(client, load_config(version), call_log)
        generator.generate("How long is my break?", CHUNKS)
        list(generator.stream("How long is my break?", CHUNKS))
        created, streamed = client.requests
        assert streamed == {**created, "stream": True}, version
        requests[version] = created
    assert requests["fix9a"]["thinking"] == {"type": "disabled"}
    assert requests["fix9a"]["model"] == "claude-haiku-5-5"
    assert requests["fix9b"]["thinking"] == {"type": "between_tools"}
    assert requests["fix9b"]["model"] == "claude-sonnet-5-5"
    for version in ("fix9a", "fix9b", "fixed"):
        assert requests[version]["output_config"]["effort"] == "medium"
    assert "thinking" not in requests["fixed"]
    assert "thinking" not in requests["baseline"]


@pytest.mark.parametrize(
    ("text", "answer", "refused"),
    [
        (v4_reply(REFUSAL_TEXT), REFUSAL_TEXT, True),
        (v4_reply(f"  {REFUSAL_TEXT}\n"), REFUSAL_TEXT, True),
        (
            v4_reply(f"{REFUSAL_TEXT} The sources only cover pay [3]."),
            f"{REFUSAL_TEXT} The sources only cover pay [3].",
            False,
        ),
        (v4_reply("This isn't covered."), "This isn't covered.", False),
    ],
)
def test_grounded_v4_refusal_is_the_text(call_log, text, answer, refused):
    """T-fix9-04: D-new-fixedv2-07 item B and PLAN.md R-02: with grounded-v4 a refusal is exactly the refusal sentence (white space at the start and the end removed); a reply that has the sentence and other text, or a refusal in other words, is a normal answer (refused false), not a stop as in fix6; generate and stream agree."""
    for method in ("generate", "stream"):
        client = FakeAnthropic(structured=lambda request: text)
        generator = GroundedV4Generator(client, load_config("fix9a"), call_log)
        if method == "generate":
            generated = generator.generate("Minimum wage in France?", CHUNKS)
        else:
            generated = list(generator.stream("Minimum wage in France?", CHUNKS))[-1]
        assert isinstance(generated, Generated)
        assert generated.text == answer
        assert (generated.text == REFUSAL_TEXT) is refused
        assert generated.markers == ((3,) if "[3]" in answer else ())


@pytest.mark.parametrize(
    ("text", "cause"),
    [
        ("You get 20 minutes [1].", "the reply is not the JSON answer"),
        (json.dumps(["A"]), "the reply is not the JSON answer"),
        (json.dumps({"refused": True}), "the reply is not the JSON answer"),
        (
            json.dumps({"answer": REFUSAL_TEXT, "refused": True}),
            "the reply needs exactly one key, a text 'answer'",
        ),
        (
            json.dumps({"answer": 5}),
            "the reply needs exactly one key, a text 'answer'",
        ),
        (v4_reply("  "), "the answer has no text"),
        (
            v4_reply("Text [4]."),
            "the answer cites source 4, but there are 3 sources",
        ),
    ],
)
def test_grounded_v4_wrong_reply_fails(call_log, text, cause):
    """T-fix9-05: RULES.md §7 (no fallback) and D-new-fix4-01: a grounded-v4 reply that is not the JSON object with exactly one text key `answer`, a blank answer, or a citation of a source that does not exist stops with GenerateError; the paid call is in the call log."""
    client = FakeAnthropic(structured=lambda request: text)
    generator = GroundedV4Generator(client, load_config("fix9a"), call_log)
    with pytest.raises(GenerateError, match="generate: " + cause.replace("[", r"\[")):
        generator.generate("How long is my break?", CHUNKS)
    assert len(call_log.path.read_text("utf-8").splitlines()) == 1


@pytest.mark.model
@pytest.mark.parametrize("version", ["fix9a", "fix9b"])
def test_real_request_with_no_thinking(version, capsys):
    """T-fix9-06: card RAG 12.5 "check the request form first (model test)", D-new-fixedv2-07 item A: one real streamed grounded-v4 request of fix9a (claude-haiku-5-5, thinking disabled) and of fix9b (claude-sonnet-5-5, thinking between_tools) with 2 sources is accepted, ends with end_turn and gives a checked Generated; the time to the first text piece and the output tokens are printed. Real API calls (2 answers, about USD 0.01)."""
    settings = load(version)
    generator = GroundedV4Generator.connect(settings, CallLog(Prices.load()))
    start = time.perf_counter()
    first = None
    items = []
    for item in generator.stream(
        "I work in Leeds. How long is my rest break in a 7-hour day?", CHUNKS[:2]
    ):
        if isinstance(item, str) and first is None:
            first = round((time.perf_counter() - start) * 1000)
        items.append(item)
    generated = items[-1]
    assert isinstance(generated, Generated) and generated.text
    assert "".join(item for item in items[:-1]).strip() == generated.text
    with capsys.disabled():
        print(
            f"\nT-fix9-06 {version}: first text {first} ms, total "
            f"{generated.calls[0].latency_ms} ms, output tokens "
            f"{generated.calls[0].output_tokens}, answer {generated.text!r}"
        )
