# Library choice for the RAG demo (card RAG 4.1)

Status: research note. All sources were checked on 2026-12-02. Labels: [verified] = read in a primary source (the LICENSE file at the release tag, official docs, PyPI JSON, the project's own source code); [reported] = secondary source; [run] = measured with code; [unknown] = not found. Source numbers [Sn] refer to "## Sources". No package was installed. Dependency counts are the direct dependencies in PyPI `requires_dist` (no extras); transitive counts are [unknown].

## Result

1. **Vector store. Preferred: plain numpy, exact cosine.** Store the vectors in one float32 matrix and the metadata in a list. Filter by region with a boolean mask, then take the top k with a stable sort. Alternative: sqlite-vec (one SQLite file, exact search, metadata columns in `WHERE`).
   - Weak points of numpy: we write the store code (about 20 lines: save, load, mask, sort). There is no index and no query language. numpy 2.5.x needs Python 3.12 or later [verified S10]; the project allows 3.11, and 2.4.6 is the newest numpy with a wheel for Python 3.11 [verified S10]. The lock can hold two numpy versions.
   - Test that can show the preference is wrong: write the store and its unit tests. If the store code (without tests) is more than about 40 lines, or if a later card needs a filter that a mask cannot express, use sqlite-vec.
2. **BM25. Preferred: SQLite FTS5 from the standard library `sqlite3` module** (`bm25()` ranking, region filter in the same `WHERE`). No new dependency. Alternative: bm25s (MIT, numpy only).
   - Weak points of FTS5: `k1` = 1.2 and `b` = 0.75 are fixed and cannot be changed [verified S14]. A lower `bm25()` value is a better match [verified S14]. The `MATCH` text has its own query syntax: a question with quotes, hyphens, or words such as `AND`, `OR`, `NEAR` must be escaped (quote each term), or the query fails or changes meaning. The tokenizer choice (`unicode61` or `porter`) changes the results.
   - Test that can show the preference is wrong: on the 15 dev questions, compare the recall@20 of FTS5 and bm25s against the gold sections. If bm25s finds the gold section for 2 or more questions that FTS5 does not, use bm25s.
3. **Reranker. Preferred: `claude-haiku-5-5` as the reranker** (no new provider, no new key; calls go through the same cache and token/cost log as the answers). Alternative: Voyage `rerank-3-lite` API (a trained reranker; a third provider).
   - Weak points of the LLM reranker: it is not a trained cross-encoder; ranking quality is [unknown] until we measure. You cannot set temperature on `claude-haiku-5-5` [verified, api-provider.md S34], so the order can change between runs. One call holds 20 chunks of about 1,000 tokens (about 21k input tokens); at USD 0.10 for each 1M input tokens, this is about USD 0.002 for each question, plus the output tokens. A prompt for a ranked list is our own code.
   - Test that can show the preference is wrong: run the fix3b pipeline on the 15 dev questions 3 times. If the kept top-4 set changes for 2 or more questions between runs, or if Voyage `rerank-3-lite` puts the gold section in the top 4 for 2 or more questions more than the LLM reranker, use Voyage.
   - Local cross-encoders (sentence-transformers, flashrank, bge-reranker) conflict with decision 0032 (needs an owner exception). They are in the table so that the owner can compare them.
4. **Ragas** 0.4.4, Apache-2.0 [verified S20, S9]. Its base install adds langchain, langchain-community, langchain-core, langchain_openai and datasets [verified S9]. Its default `RunConfig.max_retries` is 10 and it retries on each `Exception` [verified S21]: set `max_retries=1` (one attempt).
5. **Tokenizer:** tiktoken 0.14.0, MIT [verified S19, S9]. tiktoken maps `text-embedding-3-small` to `cl100k_base` [verified S22].
6. **SDK retries:** the `openai` and `anthropic` SDKs retry 2 times by default [verified S23, S24]. Set `max_retries=0` on each client (the rule: no automatic retries).

## Options

### Slot 1: vector store (local, no server)

| Criterion | numpy (plain cosine) | sqlite-vec | LanceDB | Qdrant local mode | FAISS (faiss-cpu) | Chroma |
|---|---|---|---|---|---|---|
| Latest version (PyPI) | 2.5.5, 2026-11-15 [verified S10] | 0.1.9, 2026-03-31 [verified S10] | 0.42.1, 2026-11-30 [verified S10] | 1.20.0, 2026-10-22 [verified S10] | 1.16.0, 2026-11-10 [verified S10] | 1.5.9, 2026-05-05 [verified S10] |
| Licence | BSD-3-Clause (PyPI: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0) [verified S1] | MIT or Apache-2.0 (dual) [verified S2] | Apache-2.0 [verified S3] | Apache-2.0 [verified S4] | MIT (library and wheel build) [verified S5] | Apache-2.0 [verified S6] |
| Direct dependencies | 0 | 0 | 8, including pyarrow [verified S10] | 8, including grpcio, protobuf [verified S10] | 2 (numpy, packaging) [verified S10] | 28, including onnxruntime, kubernetes, grpcio, uvicorn [verified S10] |
| Windows wheel | yes (2.4.6 for cp311) [verified S10] | yes (`win_amd64`) [verified S10] | yes (`cp311-abi3-win_amd64`) [verified S10] | pure Python [verified S10] | yes (cp311) [verified S10] | yes (`abi3-win_amd64`) [verified S10] |
| Metadata filter | boolean mask (our code) | metadata columns and partition keys in the KNN `WHERE` [verified S11] | `.where(...)`, prefilter by default [verified S12] | payload filter, same API as the server [verified S13] | none built in; ID selector or our own mask [unknown] | `where={...}` [verified S15] |
| Exact or approximate | exact | exact brute force: not stated in the docs [unknown] | exact brute force without an index [verified S12] | exact: numpy distance over all points, then `argsort` [verified S13] | exact with `IndexFlat*` [unknown] | approximate (HNSW) [verified S16] |
| Persistence | `np.save` + JSON (our code) | one SQLite file | Lance files in a folder | folder (`path=`) [verified S13] | `write_index` file; metadata separate | folder |
| Notes | 2.5.x needs Python 3.12 or later [verified S10] | "pre-v1, so expect breaking changes!" [verified S11]; needs `enable_load_extension` (see below) | heavy (pyarrow) | warns above 20,000 points [verified S13] | no metadata store | HNSW can miss a stored vector when `ef_search` is low [verified S16] |

**Extension loading for sqlite-vec.** The `sqlite3` module is not built with loadable extensions by default [verified S17]. The uv-managed Linux and macOS Pythons (python-build-standalone) use `--enable-loadable-sqlite-extensions` [verified S18]. On the contributor's Windows laptop, the project environment (uv, Python 3.15.2, SQLite 3.53.1) has `enable_load_extension` [run, `uv run --locked python -c ...`, 2026-12-02]. Loading the sqlite-vec extension itself was not run.

**Determinism.** numpy, sqlite-vec (if brute force), LanceDB without an index, and Qdrant local mode do an exact search, so the same query gives the same result. Chroma uses HNSW, an approximate index; the result can depend on build order and `ef_search` [verified S16]. For a frozen corpus and a reproducible demo, prefer an exact search. Ties: use a stable sort (`np.argsort(..., kind="stable")`).

**Size.** The corpus has a few hundred chunks. 500 x 1536 float32 = about 3 MB. An exact search over this is one matrix-vector product.

### Slot 2: BM25 keyword search

| Criterion | SQLite FTS5 (stdlib) | bm25s | tantivy (tantivy-py) | rank-bm25 |
|---|---|---|---|---|
| Latest version | the SQLite in the Python build | 0.3.17, 2026-11-27 [verified S10] | 0.27.0, 2026-10-22 [verified S10] | 0.2.2, 2022-02-16 [verified S10] |
| Licence | SQLite: public domain, "for any purpose, commercial or non-commercial" [verified S35]; part of CPython (PSF licence, not checked) | MIT [verified S7] | MIT [verified S8] | Apache-2.0 [verified S7b] |
| Direct dependencies | 0 | 1 (numpy) [verified S10] | 0 [verified S10] | 1 (numpy) [verified S10] |
| Available | FTS5 is compiled in the CPython Windows build (`SQLITE_ENABLE_FTS5`) [verified S18b] and in the uv-managed Pythons [verified S18] | pure Python wheel | `cp311-abi3-win_amd64` wheel [verified S10] | pure Python wheel |
| Ranking | `bm25()`; lower = better; `k1` = 1.2, `b` = 0.75 fixed; column weights [verified S14] | BM25 variants (parameters [unknown]) | BM25 | BM25Okapi and others |
| Region filter | `WHERE region = ?` on an `UNINDEXED` column | our code | query filter | our code |
| Maintenance | SQLite project | active (release 2026-11-27) | active | last release 2022: not maintained. Reject |

FTS5 with `bm25()` and an `UNINDEXED` region column works in the project environment on the contributor's Windows laptop (uv, Python 3.15.2, SQLite 3.53.1) [run, `uv run --locked python -c ...`, 2026-12-02].

Note: the FTS5 and SQLite version comes from the Python build. If both the laptops and CI use the same uv-managed Python version, the SQLite is the same. Whether the project forces uv-managed Python (not a system Python) is [unknown]; there is no `.python-version` file.

### Slot 3: reranker

| Criterion | LLM as the reranker (`claude-haiku-5-5` or `gpt-6-luna`) | Voyage rerank API | Cohere Rerank API | sentence-transformers `CrossEncoder` (local) | flashrank (local) |
|---|---|---|---|---|---|
| Decision 0032 (API only, no local model) | fits | fits | fits | conflicts with decision 0032 (needs an owner exception) | conflicts with decision 0032 (needs an owner exception) |
| New provider, key and cap | no | yes (a third); hard cap not found [unknown] | yes (a third); hard cap not found [unknown] | no | no |
| Price | Haiku 0.10 / 0.50 per 1M in / out [verified, api-provider.md S8] | `rerank-3` 0.05, `rerank-3-lite` 0.02 per 1M tokens; first 200M tokens free for each account [verified S25] | price not shown; "one query with up to 100 documents" = 1 search unit; trial keys "not permitted to be used for production or commercial purposes" [verified S26] | no fee | no fee |
| SDK and licence | existing `anthropic` (Apache-2.0) or `openai` (Apache-2.0) SDK [verified S24c, S23c] | `voyageai` 0.6.0, MIT [verified S27, S10] | `cohere` 7.3.2, MIT [verified S28, S10] | 6.3.0, Apache-2.0 [verified S29, S10] | 0.2.10 (2025-01-06), Apache-2.0 (file on `main`; no tag for 0.2.10) [verified S30, S10] |
| Automatic retries | `max_retries` default 2; set 0 [verified S23, S24] | `max_retries` default 0 [verified S27] | `base_max_retries` default 2 [verified S28] | none (local) | none (local) |
| Heavy dependencies | none new | requests, aiohttp, tenacity, tokenizers, langchain-text-splitters [verified S10] | fastavro, tokenizers, requests [verified S10] | torch, transformers, scikit-learn, scipy [verified S10] | onnxruntime, tokenizers [verified S10] |
| Model weight licence | API terms (see slot 6) | Voyage terms [unknown]: the terms page answered 404 | Cohere terms [unknown] | see below | default weights `prithivida/flashrank`: CC-BY-SA-4.0 [verified S31] |
| Fits rule 7 (cache each call, log tokens and cost) | yes, same cache and log as the answer calls | yes, but a third key and a third cost source | yes, but a third key; price not shown | no cost; no API log | no cost; no API log |

**Local model weights (for comparison).** Model card licences [verified S31]:

| Model | Card licence | Training data | R-12 |
|---|---|---|---|
| `cross-encoder/ms-marco-MiniLM-L6-v2` | Apache-2.0 | `sentence-transformers/msmarco` | doubt: MS MARCO is "intended for non-commercial research purposes only" [verified S32]. Reject |
| `cross-encoder/ms-marco-TinyBERT-L2-v2` | Apache-2.0 | `sentence-transformers/msmarco` | doubt, as above. Reject |
| `BAAI/bge-reranker-base` | MIT | not stated in the card metadata | passes on the licence; needs torch; decision 0032 |
| `BAAI/bge-reranker-v2-m3` | Apache-2.0 | not stated in the card metadata | passes on the licence; needs torch; decision 0032 |
| `mixedbread-ai/mxbai-rerank-xsmall-v1` | Apache-2.0 | not stated in the card metadata | passes on the licence; decision 0032 |

sentence-transformers needs torch 2.2 or later [verified S10]. The torch wheel size on Windows and CI is [unknown] (not measured).

### Slot 4: Ragas

| Item | Value |
|---|---|
| Version | 0.4.4, 2026-11-14, Python 3.9 or later [verified S10] |
| Licence | Apache-2.0 [verified S20] |
| Repository | moved to `vibrantlabsai/ragas` (PyPI project URLs) [verified S10] |
| Direct dependencies | 21, including langchain, langchain-community, langchain-core, langchain_openai, datasets, instructor, openai, tiktoken, scikit-network, pillow, diskcache, tenacity [verified S10] |
| Retries | `RunConfig.max_retries` default 10, `stop_after_attempt(max_retries)`, retries on `(Exception,)` [verified S21]. Set `max_retries=1`. Whether each Ragas path uses this wrapper is [unknown] |
| Seed | `RunConfig.seed` default 42 [verified S21] |

Ragas is the heaviest dependency of the demo. It also needs tiktoken and openai, so these two add nothing new.

### Slot 5: tokenizer for the chunker

| Item | Value |
|---|---|
| Package | tiktoken 0.14.0, 2026-08-17, MIT [verified S19, S10] |
| Encoding of `text-embedding-3-small` | `cl100k_base` (mapping in `tiktoken/model.py`) [verified S22] |
| Dependencies | regex, requests [verified S10] |
| Warning | the first use downloads `cl100k_base.tiktoken` from `openaipublic.blob.core.windows.net` and checks a SHA-256 hash; `TIKTOKEN_CACHE_DIR` sets the cache folder [verified S22b]. CI needs network for the first use, or a cached file |

### Slot 6: API models and SDKs

| Item | Terms or licence |
|---|---|
| OpenAI (`text-embedding-3-small`, `gpt-6-luna`) | Services Agreement, effective 2026-01-01: "Customer: (a) retains all ownership rights in Input; and (b) owns all Output." "OpenAI will not use Customer Content to develop or improve the Services, unless Customer explicitly agrees to such use." [verified S33] |
| Anthropic (`claude-haiku-5-5`) | Commercial Terms, effective 2025-06-17: "Customer (a) retains all rights to its Inputs, and (b) owns its Outputs." "Anthropic may not train models on Customer Content from Services." [verified S34] |
| `openai` SDK | 3.62.2, 2026-12-02, Apache-2.0 [verified S23c, S10] |
| `anthropic` SDK | 2.16.0, 2026-12-01, Apache-2.0 [verified S24c, S10] |

## Tools and licences

The table of the selected tools, with each licence, source and date, is in `README.md`, section "Tools and licences". The rows for the alternatives are in the slot tables above.

## Sources

All checked 2026-12-02.

- S1 numpy LICENSE at v2.5.5: https://github.com/numpy/numpy/blob/v2.5.5/LICENSE.txt
- S2 sqlite-vec LICENSE at v0.1.9: https://github.com/asg017/sqlite-vec/blob/v0.1.9/LICENSE-MIT , https://github.com/asg017/sqlite-vec/blob/v0.1.9/LICENSE-APACHE
- S3 LanceDB LICENSE at v0.42.1: https://github.com/lancedb/lancedb/blob/v0.42.1/LICENSE
- S4 qdrant-client LICENSE at v1.20.0: https://github.com/qdrant/qdrant-client/blob/v1.20.0/LICENSE
- S5 FAISS LICENSE at v1.16.0: https://github.com/facebookresearch/faiss/blob/v1.16.0/LICENSE ; wheel build (faiss-wheels, `main`, no tag found): https://github.com/kyamagu/faiss-wheels/blob/main/LICENSE
- S6 Chroma LICENSE at 1.5.9: https://github.com/chroma-core/chroma/blob/1.5.9/LICENSE
- S7 bm25s LICENSE at 0.3.17: https://github.com/xhluca/bm25s/blob/0.3.17/LICENSE
- S7b rank-bm25 LICENSE at 0.2.2: https://github.com/dorianbrown/rank_bm25/blob/0.2.2/LICENSE
- S8 tantivy-py LICENSE at 0.27.0: https://github.com/quickwit-oss/tantivy-py/blob/0.27.0/LICENSE
- S9 Ragas on PyPI: https://pypi.org/pypi/ragas/json
- S10 PyPI JSON (version, upload date, licence fields, `requires_dist`, wheel files): https://pypi.org/pypi/<name>/json for numpy, sqlite-vec, lancedb, qdrant-client, faiss-cpu, chromadb, bm25s, tantivy, rank-bm25, sentence-transformers, flashrank, cohere, voyageai, ragas, tiktoken, openai, anthropic
- S11 sqlite-vec README and vec0 docs: https://github.com/asg017/sqlite-vec , https://alexgarcia.xyz/sqlite-vec/features/vec0.html , https://alexgarcia.xyz/sqlite-vec/python.html
- S12 LanceDB vector search: https://docs.lancedb.com/search/vector-search
- S13 qdrant-client README and local mode source at v1.20.0: https://github.com/qdrant/qdrant-client , https://github.com/qdrant/qdrant-client/blob/v1.20.0/qdrant_client/local/local_collection.py , https://github.com/qdrant/qdrant-client/blob/v1.20.0/qdrant_client/local/qdrant_local.py
- S14 SQLite FTS5: https://www.sqlite.org/fts5.html
- S15 Chroma metadata filtering: https://docs.trychroma.com/docs/querying-collections/metadata-filtering
- S16 Chroma collection configuration (HNSW): https://docs.trychroma.com/docs/collections/configure
- S17 Python `sqlite3` docs (`enable_load_extension`): https://docs.python.org/3/library/sqlite3.html
- S18 python-build-standalone (uv Python builds): https://github.com/astral-sh/python-build-standalone/blob/main/cpython-unix/build-sqlite.sh , https://github.com/astral-sh/python-build-standalone/blob/main/cpython-unix/build-cpython.sh , https://github.com/astral-sh/python-build-standalone/blob/main/cpython-windows/build.py
- S18b CPython Windows SQLite build flags (3.11 and 3.13 branches): https://github.com/python/cpython/blob/3.11/PCbuild/sqlite3.vcxproj
- S19 tiktoken LICENSE at 0.14.0: https://github.com/openai/tiktoken/blob/0.14.0/LICENSE
- S20 Ragas LICENSE at v0.4.4: https://github.com/vibrantlabsai/ragas/blob/v0.4.4/LICENSE
- S21 Ragas `run_config.py` at v0.4.4: https://github.com/vibrantlabsai/ragas/blob/v0.4.4/src/ragas/run_config.py
- S22 tiktoken `model.py` at 0.14.0: https://github.com/openai/tiktoken/blob/0.14.0/tiktoken/model.py
- S22b tiktoken encoding download: https://github.com/openai/tiktoken/blob/0.14.0/tiktoken_ext/openai_public.py , https://github.com/openai/tiktoken/blob/0.14.0/tiktoken/load.py
- S23 openai SDK retries at v3.62.2: https://github.com/openai/openai-python/blob/v3.62.2/src/openai/_constants.py
- S23c openai SDK LICENSE at v3.62.2: https://github.com/openai/openai-python/blob/v3.62.2/LICENSE
- S24 anthropic SDK retries at v2.16.0: https://github.com/anthropics/anthropic-sdk-python/blob/v2.16.0/src/anthropic/_constants.py
- S24c anthropic SDK LICENSE at v2.16.0: https://github.com/anthropics/anthropic-sdk-python/blob/v2.16.0/LICENSE
- S25 Voyage pricing: https://docs.voyageai.com/docs/pricing
- S26 Cohere pricing: https://cohere.com/pricing
- S27 voyageai SDK at v0.6.0 (LICENSE, `client.py`): https://github.com/voyage-ai/voyageai-python/blob/v0.6.0/LICENSE , https://github.com/voyage-ai/voyageai-python/blob/v0.6.0/voyageai/client.py
- S28 cohere SDK at 7.3.2 (LICENSE, `core/http_client.py`): https://github.com/cohere-ai/cohere-python/blob/7.3.2/LICENSE , https://github.com/cohere-ai/cohere-python/blob/7.3.2/src/cohere/core/http_client.py
- S29 sentence-transformers LICENSE at v6.3.0: https://github.com/huggingface/sentence-transformers/blob/v6.3.0/LICENSE
- S30 FlashRank LICENSE (`main`): https://github.com/PrithivirajDamodaran/FlashRank/blob/main/LICENSE
- S31 Hugging Face model API (card licence): https://huggingface.co/api/models/cross-encoder/ms-marco-MiniLM-L6-v2 , https://huggingface.co/api/models/cross-encoder/ms-marco-TinyBERT-L2-v2 , https://huggingface.co/api/models/BAAI/bge-reranker-base , https://huggingface.co/api/models/BAAI/bge-reranker-v2-m3 , https://huggingface.co/api/models/mixedbread-ai/mxbai-rerank-xsmall-v1 , https://huggingface.co/api/models/prithivida/flashrank
- S32 MS MARCO terms: https://microsoft.github.io/msmarco/
- S33 OpenAI Services Agreement: https://openai.com/policies/services-agreement/
- S34 Anthropic Commercial Terms: https://www.anthropic.com/legal/commercial-terms
- S35 SQLite copyright: https://www.sqlite.org/copyright.html
