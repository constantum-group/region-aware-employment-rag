import pytest

from ragdemo.index import chunk, embed
from ragdemo.index.embed import Embedder


@pytest.fixture(autouse=True)
def embedding_cache(request, tmp_path, monkeypatch):
    """A unit test writes embedding vectors to its own temporary folder, not to
    `cache/embeddings/`. A model test uses the real cache."""
    if request.node.get_closest_marker("model") is None:
        monkeypatch.setattr(Embedder, "FOLDER", tmp_path / "embedding-cache")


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
