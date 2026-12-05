import pytest

from ragdemo.eval.faithfulness_client import FaithfulnessClient
from ragdemo.eval.judge_client import JudgeClient
from ragdemo.index import chunk, embed
from ragdemo.index.embed import Embedder


@pytest.fixture(autouse=True)
def unit_test_caches(request, tmp_path, monkeypatch):
    """A unit test writes embedding vectors, judge replies and faithfulness replies
    to its own temporary folder, not to `cache/embeddings/`, `cache/judge/` and
    `cache/faithfulness/`. A model test uses the real caches."""
    if request.node.get_closest_marker("model") is None:
        monkeypatch.setattr(Embedder, "FOLDER", tmp_path / "embedding-cache")
        monkeypatch.setattr(JudgeClient, "FOLDER", tmp_path / "judge-cache")
        monkeypatch.setattr(
            FaithfulnessClient, "FOLDER", tmp_path / "faithfulness-cache"
        )


@pytest.fixture(scope="session", autouse=True)
def model_indexes(request):
    """Before the first model test: the chunks and the index of `baseline` and
    `fixed` (T-contract-02 calls both versions). Real API calls; a second run
    uses the cache and costs nothing."""
    if not any(item.get_closest_marker("model") for item in request.session.items):
        return
    for version in ("baseline", "fixed"):
        chunk.run(version)
        embed.run(version)
