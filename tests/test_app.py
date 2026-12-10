import re

import anthropic
import httpx2
import openai
import pytest
from fake_pipeline import REFUSE_MARKER, FakePipeline
from fastapi.testclient import TestClient

from ragdemo import app
from ragdemo.contract import REFUSAL_TEXT, RESULT_KEYS
from ragdemo.files import REPO_ROOT
from ragdemo.generate.baseline import GenerateError
from ragdemo.retry import AppConfig


@pytest.fixture
def fake():
    return FakePipeline()


@pytest.fixture
def client(fake):
    return TestClient(app.create(fake, fake.stream))


def test_ask_returns_the_answer_of_each_version(client, fake):
    """T-api-01: card RAG 9.1, ARCHITECTURE.md §2.25: POST /ask sends the
    question, the region and the version to answer() and returns its result with
    exactly the 7 keys of §2.2, for baseline and fixed. Without region and
    version, answer() gets None and the default version fixed."""
    for version in ("baseline", "fixed"):
        response = client.post(
            "/ask", json={"question": "Q?", "region": "NI", "version": version}
        )
        assert response.status_code == 200
        assert tuple(response.json()) == RESULT_KEYS
        assert response.json()["sources"][0]["url"].startswith("https://www.nidirect")
    assert client.post("/ask", json={"question": "Q?"}).status_code == 200
    assert fake.calls == [
        ("Q?", "NI", "baseline"),
        ("Q?", "NI", "fixed"),
        ("Q?", None, "fixed"),
    ]


def test_ask_returns_a_refusal(client):
    """T-api-02: card RAG 9.3, PLAN.md R-02: a refusal of answer() comes back
    with refused true and the exact refusal text."""
    response = client.post("/ask", json={"question": f"Q {REFUSE_MARKER}"})
    assert response.status_code == 200
    assert response.json()["refused"] is True
    assert response.json()["answer"] == REFUSAL_TEXT


def test_ask_refuses_a_wrong_input(client, fake):
    """T-api-03: card RAG 9.1, ARCHITECTURE.md §2.25: a wrong input gives HTTP
    422. An input that answer() refuses gives its AnswerInputError text; a region
    that is not GB or NI, or no question, is refused before answer()."""
    cases = [
        ({"question": "  "}, "pipeline: question must be a text"),
        ({"question": "Q?", "version": "fix9"}, "pipeline: no config for version"),
    ]
    for body, start in cases:
        response = client.post("/ask", json=body)
        assert response.status_code == 422
        assert response.json()["detail"].startswith(start)
    assert (
        client.post("/ask", json={"question": "Q?", "region": "UK"}).status_code == 422
    )
    assert client.post("/ask", json={}).status_code == 422
    assert fake.calls == []


def test_ask_gives_a_pipeline_error_with_its_module_and_cause():
    """T-api-04: card RAG 9.3, RULES.md §7: a pipeline error gives HTTP 502 with
    the error text (module name and cause); a result that breaks the contract
    gives HTTP 502 with the contract problem. There is no retry."""
    calls = []

    def failing(question, asker_region=None, version="fixed"):
        calls.append(question)
        raise GenerateError("generate: the model stopped: max_tokens")

    response = TestClient(app.create(failing, FakePipeline().stream)).post(
        "/ask", json={"question": "Q?"}
    )
    assert response.status_code == 502
    assert response.json() == {"detail": "generate: the model stopped: max_tokens"}
    assert calls == ["Q?"]

    def broken(question, asker_region=None, version="fixed"):
        return {"answer": "A"}

    response = TestClient(app.create(broken, FakePipeline().stream)).post(
        "/ask", json={"question": "Q?"}
    )
    assert response.status_code == 502
    assert response.json()["detail"].startswith("contract: the result keys are wrong")


def test_ask_gives_a_provider_error_with_its_module_and_cause():
    """T-api-08: card RAG 9.3 (API down, timeout), RULES.md §7: an error of the
    openai or anthropic SDK (a timeout, no connection) gives HTTP 502 with the SDK
    name, the error class and the cause. There is no retry."""
    errors = [
        openai.APITimeoutError(
            request=httpx2.Request("POST", "https://api.openai.com")
        ),
        anthropic.APIConnectionError(
            request=httpx2.Request("POST", "https://api.anthropic.com")
        ),
    ]
    details = [
        "openai: APITimeoutError: Request timed out.",
        "anthropic: APIConnectionError: Connection error.",
    ]
    for error, detail in zip(errors, details, strict=True):

        def failing(question, asker_region=None, version="fixed", error=error):
            raise error

        response = TestClient(app.create(failing, FakePipeline().stream)).post(
            "/ask", json={"question": "Q"}
        )
        assert response.status_code == 502
        assert response.json() == {"detail": detail}


def test_pages_without_the_manifest_gives_the_module_and_cause(
    client, tmp_path, monkeypatch
):
    """T-api-09: RULES.md §7: when data/manifest.csv does not exist, GET /pages
    gives HTTP 502 with the module name and the cause."""
    monkeypatch.setattr(app, "MANIFEST_CSV", tmp_path / "manifest.csv")
    response = client.get("/pages")
    assert response.status_code == 502
    assert response.json() == {"detail": "app: data/manifest.csv: file not found"}


def test_health_and_pages(client):
    """T-api-05: card RAG 9.1 and 9.2: GET /health answers ok; GET /pages gives
    the title and the region of each page of data/manifest.csv (44 pages of
    corpus-v1) for the source cards."""
    assert client.get("/health").json() == {"status": "ok"}
    pages = client.get("/pages").json()
    assert len(pages) == 44
    assert pages["https://www.gov.uk/carers-leave"] == {
        "title": "Unpaid carer’s leave",
        "region": "GB",
    }
    assert {page["region"] for page in pages.values()} == {"GB", "NI"}


def test_make_app_binds_to_localhost_only():
    """T-api-06: card RAG 9.4, PLAN.md R-15: `make app` starts the app factory
    with uvicorn on 127.0.0.1 only."""
    makefile = (REPO_ROOT / "Makefile").read_text(encoding="utf-8")
    assert (
        "\tuv run --locked uvicorn ragdemo.app:create --factory --host 127.0.0.1\n"
        in makefile
    )
    assert "0.0.0.0" not in makefile


def test_page_has_the_attribution_and_no_images(client):
    """T-app-01: card RAG 9.2, PLAN.md R-11 and §7: GET / gives the ask page with
    the exact OGL attribution line, the region choices GB and NI, no image, no
    logo and no script from an other site (the page works with no network)."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    page = response.text
    attribution = (
        "Contains public sector information licensed under the Open Government "
        "Licence v3.0."
    )
    assert attribution in page
    assert '<option value="GB">' in page and '<option value="NI">' in page
    assert "<img" not in page and "logo" not in page.lower()
    assert "<script src" not in page and "<link" not in page


def test_page_versions_are_the_app_versions():
    """T-app-07: card RAG 12.10, D-new-fixedv2-12, ARCHITECTURE.md §2.26 and §2.39:
    the version choices of the ask page are the versions of config/app.yaml
    app_versions (baseline, fixed, fixed-v2) and "both"; the first (default)
    choice is fixed-v2; each version has a name and a wait text; "both" is
    baseline and fixed-v2; only the versions that think say "Thinking…"."""
    page = (REPO_ROOT / "app" / "index.html").read_text(encoding="utf-8")
    select = re.search(r'<select name="version">(.*?)</select>', page, re.DOTALL)
    choices = re.findall(r'<option value="([^"]+)">', select.group(1))
    versions = AppConfig.load().app_versions
    assert versions == ["baseline", "fixed", "fixed-v2"]
    assert choices[0] == "fixed-v2"
    assert sorted(choices) == sorted([*versions, "both"])
    names = re.search(r"static #names = \{(.*?)\};", page).group(1)
    waits = re.search(r"static #waits = \{(.*?)\};", page, re.DOTALL).group(1)
    key = r'"?([\w-]+)"?: "'
    assert re.findall(key, names) == versions
    assert re.findall(key, waits) == versions
    assert 'static #sideBySide = ["baseline", "fixed-v2"];' in page
    assert '"fixed-v2": "Writing the answer…"' in waits
    assert waits.count("Thinking…") == 2


def test_page_links_each_number_of_a_citation_group():
    """T-app-08: card RAG 12.10, ARCHITECTURE.md §2.26: fixed-v2 writes citation
    groups such as [3, 6]; the page splits the answer on [n] and on [n, m, …], so
    each number of a group is a link to its source card (#citation) and the text of
    the answer does not change; a single [n] stays one link "[n]". The render is
    checked in L-app-06."""
    page = (REPO_ROOT / "app" / "index.html").read_text(encoding="utf-8")
    assert r"text.split(/\[(\d+(?:,\s*\d+)*)\]/)" in page
    assert r"text.split(/\[(\d+)\]/)" not in page
    assert "static #citation(version, number, text, count)" in page
    assert "AskPage.#citation(version, piece, piece, count)" in page
    assert "part.split(/(,\\s*)/)" in page
    assert "AskPage.#citation(version, part, `[${part}]`, count)" in page


@pytest.mark.model
def test_real_ask_for_both_versions():
    """T-api-07: card RAG 9.1 "Done when": POST /ask on the real answer() returns
    an answer with sources for baseline and for fixed. Real API calls (2 answers)."""
    client = TestClient(app.create())
    for version in ("baseline", "fixed"):
        response = client.post(
            "/ask",
            json={
                "question": "How long is the rest break for a 7-hour day?",
                "region": "GB",
                "version": version,
            },
        )
        assert response.status_code == 200
        assert response.json()["answer"]
        assert response.json()["sources"]
