import logging
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from fastapi.testclient import TestClient
from test_pipeline import FakeBuild
from test_stream import QUESTION, lines

from ragdemo import app, pipeline
from ragdemo.contract import check_result
from ragdemo.costs import CallLog, Prices
from ragdemo.index.embed import Embedder
from ragdemo.retry import Retry
from ragdemo.settings import load_config


def loaded(tmp_path, monkeypatch, versions=("baseline", "fixed")):
    """The LoadedVersions stream of `versions` with fake clients; `build.versions`
    records each build."""
    build = FakeBuild(tmp_path)
    monkeypatch.setattr(pipeline, "build", build)
    return build, app.LoadedVersions.build(
        list(versions), Retry(2, 1.0, sleep=lambda wait: None)
    )


def test_versions_are_built_one_time(tmp_path, monkeypatch, caplog):
    """T-app-03: card RAG 12.3, ARCHITECTURE.md §2.39: LoadedVersions.build builds each
    version of app_versions one time and logs app_versions and the load time of
    each version; 3 requests to
    /ask/stream for each version build nothing more, and each gives the sources,
    text pieces and a checked result."""
    with caplog.at_level(logging.INFO, logger="ragdemo.app"):
        build, stream = loaded(tmp_path, monkeypatch)
    assert build.versions == ["baseline", "fixed"]
    logged = [record.getMessage() for record in caplog.records]
    assert "app: app_versions=['baseline', 'fixed']" in logged
    assert any(line.startswith("app: version baseline loaded in ") for line in logged)
    assert any(line.startswith("app: version fixed loaded in ") for line in logged)

    client = TestClient(app.create(answer=None, stream=stream))
    for version in ("baseline", "fixed"):
        for number in range(3):
            body = {
                "question": f"{QUESTION} {number}",
                "region": "GB",
                "version": version,
            }
            events = lines(client.post("/ask/stream", json=body))
            assert events[0]["type"] == "sources" and events[0]["sources"]
            assert events[-1]["type"] == "result"
            check_result(events[-1]["result"])
    assert build.versions == ["baseline", "fixed"]


def test_latency_has_no_build_time(tmp_path, monkeypatch):
    """T-app-04: card RAG 12.3, §2.39: with a loaded pipeline, latency_ms of the
    result does not hold the build time (a build that takes 0.3 s); the eval
    path answer_stream() still holds it (the measured versions do not change)."""
    build = FakeBuild(tmp_path)

    def slow(version, retry=None):
        time.sleep(0.3)
        return build(version, retry)

    monkeypatch.setattr(pipeline, "build", slow)
    stream = app.LoadedVersions.build(["fixed"], Retry(0, 1.0))
    result = list(stream(QUESTION, "GB", "fixed"))[-1]["result"]
    assert result["latency_ms"] < 300
    result = list(pipeline.answer_stream(QUESTION, "GB", "fixed"))[-1]["result"]
    assert result["latency_ms"] >= 300


def test_wrong_or_unloaded_version(tmp_path, monkeypatch):
    """T-app-05: card RAG 12.3, §2.39, RULES.md §7 (no silent fallback): a wrong
    input gives HTTP 422 with the message of check_answer_inputs; a known version
    that is not in app_versions gives HTTP 422 `app: version 'fix3a' is not
    loaded (...)`; neither builds a pipeline."""
    build, stream = loaded(tmp_path, monkeypatch, versions=("fixed",))
    client = TestClient(app.create(answer=None, stream=stream))
    response = client.post("/ask/stream", json={"question": " "})
    assert response.status_code == 422
    assert response.json()["detail"].startswith("pipeline: question must be a text")
    response = client.post("/ask/stream", json={"question": "Q", "version": "fix9"})
    assert response.status_code == 422
    assert response.json()["detail"].startswith("pipeline: no config for version")
    response = client.post("/ask/stream", json={"question": "Q", "version": "fix3a"})
    assert response.status_code == 422
    assert response.json() == {
        "detail": "app: version 'fix3a' is not loaded "
        "(config/app.yaml app_versions: fixed)"
    }
    assert build.versions == ["fixed"]


def test_cache_writes_of_two_threads(tmp_path, monkeypatch):
    """T-app-06: card RAG 12.3, ARCHITECTURE.md §2.13 and §2.39: the versions of
    the app (side by side) store the vector of the same new question in two
    threads; 16 writes of one text from 8 threads and 2 embedders give no error
    and one cache file with the vector, and no temporary file."""
    monkeypatch.setattr(Embedder, "FOLDER", tmp_path / "embeddings")
    log = CallLog(Prices.load(), tmp_path / "calls.jsonl")
    embedders = [
        Embedder(None, load_config(version), log) for version in ("baseline", "fixed")
    ]
    vector = np.arange(4, dtype=np.float32)

    def store(number):
        embedders[number % 2]._store("A new question?", vector)

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(store, range(16)))
    files = sorted(path.name for path in (tmp_path / "embeddings").iterdir())
    assert len(files) == 1 and files[0].endswith(".npy")
    assert np.array_equal(np.load(tmp_path / "embeddings" / files[0]), vector)
