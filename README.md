# Region-aware employment RAG

A document assistant over UK employment guidance, built two times: a realistic baseline first, then a fixed version. The result is the measured difference between them on a frozen set of test questions.

The documents are public guidance from two regions with different employment law: Great Britain (GOV.UK) and Northern Ireland (nidirect). A question from a worker in one region must get the rule of that region, with links to the passages that support the answer. When the documents do not answer a question, the assistant must say so.

**Status:** in development. The corpus and the two test sets are frozen. `baseline` and `fixed` ran on the first test set, and `baseline`, `fixed` and `fixed-v2` ran on the second test set (`test-v2`). The results below are final for these runs. The fixed version that the demo shows is `fixed-v2` (D-new-fixedv2-12); the app page shows it as its first choice (card RAG 12.10). The video is not made yet.

Video: not made yet.

## Results

The test set has 40 questions (33 answerable: 15 single, 10 trap, 8 multi; 7 unanswerable). It was committed before any tuning, and it ran one time for `baseline` and one time for `fixed` (R-08). Each number below comes from `results/comparison.md`, the result of `make compare A=baseline B=fixed SET=test` (R-09, R-10).

| Metric (test set)                              | `baseline`   | `fixed`      |
| ---------------------------------------------- | ------------ | ------------ |
| Correctness (mean, 33 answerable)              | 0.712        | 0.833        |
| Correct / partial / wrong                      | 21 / 5 / 7   | 25 / 5 / 3   |
| Correctness on trap questions (10)             | 0.350        | 0.850        |
| Wrong-region answers (10 trap)                 | 5/10         | 0/10         |
| Correct refusals (7 unanswerable)              | 0/7          | 7/7          |
| False refusals (33 answerable)                 | 0/33         | 2/33         |
| Faithfulness (mean)                            | 0.721        | 0.799        |
| Answers with a citation                        | 0/33         | 32/33        |
| Supported citations                            | none judged  | 182/228      |
| Hit@4 (section)                                | 32/33        | 31/33        |
| Cost per question (mean, USD)                  | 0.000877     | 0.000808     |
| Latency p50 / p95 (ms)                         | 4721 / 7878  | 5258 / 9489  |

- The largest change is on the trap questions: the region filter stops answers with the rule of the other region.
- `fixed` refuses each question that the documents do not cover; `baseline` refused none.
- Costs: 2 false refusals (one is a disagreement of two judges), 2 gold sections not found because the chunks are smaller (Hit@4 section 31/33 against 32/33), and slower answers (p50 5258 ms against 4721 ms).
- `eval/ablation.md` §7 compares each number with the targets written before the run, and gives the run-to-run spread. `docs/limits.md` §2 gives each failed test answer with its cause.

### Second test set: `test-v2`, with `fixed-v2`

A second fixed version, `fixed-v2`, aims at faster and more precise answers (PLAN.md R-18): `fixed` + Claude Sonnet 5.5 with no thinking + a search line for each chunk in the keyword search (`data/context/`, written by Claude Haiku 5.5; `make chunk`, `make context` and `make index` with `VERSION=fixed-v2` need no line request on a fresh clone). It was selected on dev (`eval/ablation.md` §2.12). There, its faithfulness (0.847) was 0.003 below its target. It is measured on a second test set, `test-v2`. This set has 40 new questions with the same kinds and counts. It was frozen before `fixed-v2` was tuned. Each of the three versions ran one time on it (R-18). Each number of the table comes from `results/<version>/test-v2/table.md` and from the comparisons of the three pairs (`make compare A=<a> B=<b> SET=test-v2`, `results/compare/*_test-v2.md`).

| Metric (test-v2)                               | `baseline`    | `fixed`       | `fixed-v2`    | Target of `fixed-v2` |
| ---------------------------------------------- | ------------- | ------------- | ------------- | -------------------- |
| Correctness (mean, 33 answerable)              | 0.712         | 0.848         | 0.758         | 0.90                 |
| Correct / partial / wrong                      | 22 / 3 / 8    | 24 / 8 / 1    | 23 / 4 / 6    | —                    |
| Correctness on trap questions (10)             | 0.400         | 0.800         | 0.550         | —                    |
| Wrong-region answers (10 trap)                 | 4/10          | 0/10          | 0/10          | 0                    |
| Correct refusals (7 unanswerable)              | 0/7           | 7/7           | 7/7           | all                  |
| False refusals (33 answerable)                 | 0/33          | 0/33          | 0/33          | 1 or fewer           |
| Faithfulness (mean)                            | 0.700         | 0.757         | 0.784         | 0.85                 |
| Supported citations                            | none judged   | 158/195       | 180/211       | —                    |
| Hit@4 (section)                                | 32/33         | 33/33         | 33/33         | —                    |
| Cost per question (mean, USD)                  | 0.000909      | 0.000779      | 0.007701      | 0.01                 |
| First words p50 (ms, eval runner)              | 4142          | 5246          | 1516          | 1,500                |
| Full answer p50 / p95 (ms)                     | 5750 / 10052  | 5696 / 9328   | 2620 / 4079   | p95 4,000            |

- `fixed-v2` is faster: the first words come after about 1.5 s against 5.2 s, and the full answer p95 is 4.1 s against 9.3 s.
- `fixed-v2` is less correct than `fixed` on `test-v2` (0.758 against 0.848), mostly on the trap questions (0.550 against 0.800). On dev it was more correct (0.950 against 0.883, `eval/ablation.md` §2.10 and §2.12); the dev gain did not hold on the new questions (§8.2).
- `fixed-v2` costs about 10 times more for each answer (USD 0.0077 against 0.0008), still below its target of USD 0.01.
- `fixed-v2` meets 4 of its 8 targets; it misses the correctness, the faithfulness, and the two speed targets by 16 ms and 79 ms. `docs/limits.md` §4 gives each failed `test-v2` answer of `fixed-v2` with its cause.
- Hand check of the failures (`eval/judge-check.md` §"test-v2"): 3 `wrong` labels of `fixed-v2` are judge errors (the answer adds a true detail of its cited source), and one more is `partial`, as for `fixed`. With these labels the correct score is 0.864 for `fixed-v2` and 0.848 for `fixed` (no label of `fixed` changes). The table keeps the judge numbers. Only the answers that the judge did not label `correct` were checked.
- Faithfulness counts a fact of the question as unsupported, also the town of the asker that each answer names to give the region (`docs/limits.md` §1). This lowers the faithfulness of short, correct answers.
- The demo shows `fixed-v2` (D-new-fixedv2-12): it is as correct as `fixed` after the hand check, faster, and a little more faithful, for about 10 times the cost. Its answer model has no thinking, so a first sentence can be wrong when the rest of the answer is correct (`v-trap-02`).
- In the app (`make app`), the first question after the start or after an idle period shows its sources after about 2 s, the next ones after 0.2 to 0.4 s (`docs/production.md` §1.1).

## What changed and why

The error analysis of the baseline on the development questions (`eval/error-analysis.md`) found three causes of failed answers: the answer gave the rule of the wrong region, the answer did not refuse a question that the documents do not cover, and the answer was incomplete. Retrieval found the correct page for each answerable question. Each fix is one step on the version before it, and each step is measured on the development questions (`eval/ablation.md`). A fix that does not help is removed from the final version, and `eval/ablation.md` says why.

| Version      | Adds to the version before it                                                        |
| ------------ | ------------------------------------------------------------------------------------ |
| `baseline`   | Chunks of about 1,000 tokens, vector search top 4, the prompt "answer the question"  |
| `fix1`       | Chunks at the section borders (500 tokens or fewer), each with the region and the page title |
| `fix2`       | Region filter: the region of the asker, else the region named in the question        |
| `fix3a`      | Hybrid search: keyword search (BM25) and vector search, merged by reciprocal rank fusion |
| `fix3b`      | A reranker model sorts the merged top 20 and keeps the top 4 (`fix3b-top6`: top 6)   |
| `fix4`       | Grounded prompt: numbered sources, a citation for each claim, the exact refusal sentence, JSON reply |
| `fix5`       | `fix3a` with a grounded prompt that also keeps each condition of a rule and one fact in each sentence; no reranker |
| `fix5-top8`  | `fix5` with the top 8 chunks                                                          |
| `fix7`       | `fix5-top8` with a prompt rule for complete answers                                   |
| `fixed`      | The final version, equal to `fix7` (tag `fixed-v1`): section chunks, region filter, hybrid search top 8, grounded prompt |

`fix3b` (the reranker: a small gain for a higher cost and time, and its chunks change between runs) and `fix6` (less model thinking: a reply error, and only a small time gain) are not in `fixed`. `eval/ablation.md` gives the development results of each version.

## How this maps to your stack

This project uses small parts (numpy, SQLite FTS5, the provider SDKs) so that each step is easy to read and to measure. Each fix has a usual part in LangChain and in the common vector stores [reported, 2026-12-05: [EnsembleRetriever](https://reference.langchain.com/python/langchain-classic/retrievers/ensemble/EnsembleRetriever), [LLMListwiseRerank](https://python.langchain.com/api_reference/langchain/retrievers/langchain.retrievers.document_compressors.listwise_rerank.LLMListwiseRerank.html), [contextual compression](https://python.langchain.com/docs/how_to/contextual_compression), [MarkdownHeaderTextSplitter](https://docs.langchain.com/oss/python/integrations/splitters/markdown_header_metadata_splitter), [Qdrant metadata filter](https://reference.langchain.com/python/langchain-qdrant/vectorstores/MetadataFilter)]:

| Fix | This project | LangChain | Vector store |
| --- | ------------ | --------- | ------------ |
| `fix1` section chunks with a header | `SectionChunker` (`src/ragdemo/index/chunk.py`) | `MarkdownHeaderTextSplitter`, then a size splitter (`langchain-text-splitters`) | any |
| `fix2` region filter | a filter on the `region` field of each chunk | a metadata filter in the retriever `search_kwargs` | pgvector (`langchain-postgres` `PGVector`), Pinecone and Qdrant metadata (payload) filters |
| `fix3a` hybrid search | SQLite FTS5 BM25 and numpy vectors, reciprocal rank fusion (k = 60) | `EnsembleRetriever` with `BM25Retriever` and a vector retriever (reciprocal rank fusion) | PostgreSQL full-text search beside pgvector; Pinecone and Qdrant sparse vectors |
| `fix3b` rerank | one `claude-haiku-5-5` call that ranks the 20 passages | `ContextualCompressionRetriever` with `LLMListwiseRerank` | any |
| `fix4` grounded prompt | `prompts/fixed.txt` and the structured output of the API | a chat prompt template and `with_structured_output` | any |
| Vector store | numpy exact cosine search over a few hundred chunks (fix1: 437) | a `VectorStore` retriever | pgvector, Pinecone or Qdrant for a larger corpus |

## How it is measured

- **Questions.** 34 development questions (35 when `fixed` was selected; one was removed after the owner's check) and 40 test questions, written by the team with a gold answer and a gold source for each one. Each question has a kind: single page, trap (the rule is different in the two regions), multi page, or unanswerable. The test questions were committed and tagged `test-set-frozen` before any pipeline ran on them; `eval/frozen.sha256` holds their hash, and the runner refuses a changed test file. Only the development questions were used to select the fixes.
- **Metrics.** Answer correctness (an LLM judge against the gold answer: correct 1, partial 0.5, wrong 0), faithfulness (Ragas), Hit@4 of the gold page and section, citations (answers with a citation, citations that support their claim), correct and false refusals, wrong-region answers on trap questions, cost and latency (p50 and p95) for each question.
- **Judge check.** The judge labels were checked by hand on the baseline development run (card RAG 5.9). The target is 80% agreement or more with the hand labels. `eval/judge-check.md` gives the agreement, the method, the reviewed result and each difference. On `test-v2`, the failures of `fixed` and `fixed-v2` were also checked by hand (same file, section "test-v2").
- **Groups.** The table gives each metric for all questions and for each kind of question. The development set has 12 single-page, 8 trap, 7 multi-page and 7 unanswerable questions; the test set has 15, 10, 8 and 7. A mean of a group of 7 to 15 questions has a large spread.

## Run it yourself

Requirements: [uv](https://docs.astral.sh/uv/) 0.13.9 or newer, and `make`. On Windows, use Git Bash. The answers, the index and the evaluation need an OpenAI and an Anthropic API key.

1. Install the locked dependencies and run the unit tests (no API key, no API call):

   ```bash
   uv sync --locked
   uv run --locked python tools/check.py unit     # lint, format check and unit tests
   make validate-questions                         # check the question sets against corpus-v1
   ```

2. Copy `.env.example` to `.env` and put in the two keys (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`). Never commit `.env`.
3. Make the chunks and the index of a version. The corpus `corpus-v1` is in the repository, so you do not need `make ingest`. The index is not in the repository.

   ```bash
   make chunk VERSION=baseline
   make index VERSION=baseline                     # real API calls; cached vectors cost no call
   ```

4. Ask a question:

   ```bash
   make ask QUESTION="How long is my rest break?" REGION=NI VERSION=baseline
   ```

5. Run the evaluation on the development questions, and compare two versions:

   ```bash
   make eval VERSION=baseline SET=dev               # run, score, and write results/baseline/dev/table.md and table.csv
   make compare A=baseline B=fixed SET=dev          # write results/compare/baseline_vs_fixed_dev.md and .csv
   ```

   The repository has the saved answers of each version, so `make eval` makes no new answer call for a saved run. The judge replies are not in the repository (`cache/` is git-ignored): on a new clone, `make eval` pays for the judge again (about USD 0.37 for `baseline` on dev, 2026-12-07), and a few judge labels can be different from the saved table. After that, the cached judge replies are not paid for again. The runs A and B of `make compare` must use the same question file. The test set runs one time for `baseline` and one time for `fixed`. `make compare A=baseline B=fixed SET=test` writes `results/comparison.md`.

6. Start the local ask page. First make the index of each version of the page: `make chunk` and `make index` for `baseline` and `fixed`; for `fixed-v2`, `make chunk`, `make context` (the search lines are in the repository, so it makes no request) and `make index`, each with `VERSION=fixed-v2`.

   ```bash
   make app                                         # http://127.0.0.1:8000, real API calls
   ```

   The page shows `fixed-v2`, the fixed version of the demo, as its first choice. It can also show `fixed` (Fixed v1), `baseline`, or `baseline` and `fixed-v2` side by side. The page uses `POST /ask/stream`: the sources show first, then the answer text while the model writes it. Only this stream route retries a model API call (after a connection error, HTTP 429 or HTTP 5xx). `POST /ask`, `answer()` and the evaluation have no retry.

`make showcase OUT=<folder> [VIDEO=<link>]` writes the public showcase (PLAN.md R-19, ARCHITECTURE.md §2.41): the results, the method and the failures, with no source code. `docs/production.md` gives what a production system needs in addition to this local app. `make costs` prints the number of API calls and their cost. `docs/interface.md` gives the `answer()` and HTTP interfaces. `ARCHITECTURE.md` gives the module contracts and the data formats, `DECISIONS.md` the technical decisions and `TESTS.md` the tests.

## Data: UK employment guidance (`corpus-v1`)

The documents are public guidance from GOV.UK and nidirect. They stand in for the policies of a company: the same pipeline works on the documents of a company, where the rules also differ by region, country or team.

The pages were fetched on 2026-11-29. `data/topics.csv` lists the topics and their pages. `data/processed/` has one JSON file for each page, split into sections. `data/manifest.csv` lists each page with its word count and the hashes of its raw and processed files.

| Region | Source | Pages | Sections | Words |
|---|---|---:|---:|---:|
| GB (England, Wales and Scotland) | [GOV.UK](https://www.gov.uk/) | 20 | 336 | 23,174 |
| NI (Northern Ireland) | [nidirect](https://www.nidirect.gov.uk/) | 24 | 266 | 23,395 |
| Total | | 44 | 602 | 46,569 |

Words per topic (a page counts in each topic that lists it). The rules differ between the two regions in 11 of the 20 topics:

| Topic | GB words | NI words | Rules differ between GB and NI |
|---|---:|---:|---|
| holiday entitlement | 2,296 | 852 | no |
| bank holidays | 737 | 270 | yes |
| sick pay | 690 | 1,178 | no |
| maternity leave | 1,016 | 747 | no |
| paternity leave | 1,698 | 980 | yes |
| parental leave | 533 | 692 | yes |
| parental bereavement leave | 1,627 | 2,587 | yes |
| carer's leave | 570 | 622 | yes |
| time off for dependants | 591 | 1,258 | no |
| flexible working | 1,101 | 1,895 | yes |
| rest breaks | 965 | 1,052 | no |
| notice periods | 518 | 982 | no |
| redundancy | 2,118 | 2,577 | yes |
| unfair dismissal | 1,119 | 837 | yes |
| minimum wage | 459 | 1,903 | no |
| discrimination at work | 662 | 1,294 | yes |
| tribunal claims | 2,766 | 437 | yes |
| sunday working | 325 | 688 | yes |
| working time limits | 753 | 977 | no |
| shared parental leave | 2,630 | 1,567 | no |

The corpus files of `corpus-v1` do not change. `make ingest` (fetch, parse, manifest) fetches the pages as they are on that day and writes new corpus files over the files of `corpus-v1`. Use it only to make a new corpus version. The raw pages of `corpus-v1` are not in this repository.

### Attribution

Contains public sector information licensed under the Open Government Licence v3.0.

The sources, the licence and the changes that we made to the text are in [ATTRIBUTION.md](ATTRIBUTION.md). This project is not endorsed by GOV.UK, nidirect or any government body.

## Tools and licences

Each tool and model in this table allows commercial use. No package in this table has an AGPL or non-commercial licence, and no package has a GPL licence as its own licence. Two wheels include compiled libraries whose licence files name GPL or LGPL: scipy includes libgfortran (GPL-3.0-or-later WITH GCC-exception-3.1, which permits use by programs under other licences) and libquadmath (LGPL-2.1-or-later), both linked dynamically; pillow includes FreeType (the FreeType License or GPLv2, at the user's choice) and liblzma of XZ Utils (public domain; the GPL and LGPL texts in its notice are for other parts of XZ Utils). This project does not distribute these wheels: uv installs them on the computer of each user. The card that adds a library also checks the licence of each package that the library needs. The research is in `docs/research/libraries.md` and `docs/research/api-provider.md`. The vector store is accepted (D-new-libraries-01 in `DECISIONS.md`). The keyword search and the reranker are candidates: cards RAG 7.3 and 7.4 decide them with measured results (D-new-libraries-02 and 03).

| Tool | Use | Licence | Source | Checked |
|---|---|---|---|---|
| numpy 2.4.6 | vector store (exact cosine search) | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | the LICENSE file in the wheel at the locked version (uv locked 2.4.6 for `requires-python >=3.11`) | 2026-12-03 |
| SQLite FTS5 (Python `sqlite3`) | BM25 keyword search | Public domain | https://www.sqlite.org/copyright.html | 2026-12-02 |
| tiktoken 0.14.0 | token counts for the chunker | MIT | https://github.com/openai/tiktoken/blob/0.14.0/LICENSE | 2026-12-02 |
| ragas 0.4.4 | faithfulness metric (card RAG 5.3) | Apache-2.0 | the LICENSE file in the wheel at the locked version | 2026-12-03 |
| instructor 1.18.0 | structured replies inside ragas | MIT | the LICENSE file in the wheel at the locked version | 2026-12-03 |
| langchain 1.5.2, langchain-classic 1.1.0, langchain-core 1.8.5, langchain-openai 1.8.5, langchain-protocol 0.0.22, langchain-text-splitters 1.2.0, langgraph 1.2.25, langgraph-checkpoint 4.3.2, langgraph-prebuilt 1.1.3, langgraph-sdk 0.4.14, langsmith 0.16.6 | needed by ragas | MIT | the LICENSE file in each wheel at the locked version | 2026-12-03 |
| langchain-community 0.4.2 | needed by ragas | MIT | the wheel has no licence file: the package metadata (MIT) and the LICENSE file of https://github.com/langchain-ai/langchain-community (MIT) | 2026-12-03 |
| datasets 5.2.0, huggingface-hub 2.5.0, hf-xet 1.8.0, pyarrow 26.0.1, diskcache 5.6.3, tenacity 9.2.1, multidict 7.2.1, aiosignal 1.4.0, frozenlist 1.8.0, propcache 0.5.4, yarl 1.25.1, requests-toolbelt 1.0.0, distro 1.9.0, tzdata 2026.6 | needed by ragas | Apache-2.0 | the LICENSE file in each wheel at the locked version | 2026-12-03 |
| aiohttp 3.14.5; ormsgpack 1.13.1 | needed by ragas | Apache-2.0 AND MIT; Apache-2.0 OR MIT | the LICENSE file in each wheel at the locked version | 2026-12-03 |
| orjson 3.13.0; tqdm 4.70.1 | needed by ragas | MPL-2.0 AND (Apache-2.0 OR MIT); MPL-2.0 AND MIT (we do not change their files) | the LICENSE file in each wheel at the locked version | 2026-12-03 |
| click 8.5.1, dill 0.4.1, fsspec 2026.9.0, httpcore 1.0.9, httpx 0.29.0, jinja2 3.1.6, jsonpatch 1.48, jsonpointer 3.12, markupsafe 3.0.4, multiprocess 0.70.19, networkx 3.6.1, pandas 3.1.2, python-dateutil 4.0.0, scipy 1.17.1, uuid-utils 0.20.0, websockets 17.4, zstandard 0.25.0 | needed by ragas | BSD-3-Clause (pandas and scipy also give the licences of the code that they include) | the LICENSE file in each wheel at the locked version | 2026-12-03 |
| scikit-network 0.33.5; nest-asyncio 1.6.0, xxhash 4.1.0 | needed by ragas | BSD; BSD-2-Clause | the LICENSE file in each wheel at the locked version | 2026-12-03 |
| annotated-doc 0.0.7, appdirs 1.4.4, attrs 26.1.0, httpx-sse 0.4.3, markdown-it-py 4.3.0, mdurl 0.1.2, pydantic-settings 2.16.4, rich 15.0.0, sqlalchemy 2.1.9, typer 0.29.3 | needed by ragas | MIT | the LICENSE file in each wheel at the locked version | 2026-12-03 |
| pillow 13.0.0; shellingham 1.5.4; aiohappyeyeballs 2.7.1 | needed by ragas | MIT-CMU; ISC; PSF-2.0 | the LICENSE file in each wheel at the locked version | 2026-12-03 |
| openai (Python SDK) 3.62.2 | OpenAI API calls | Apache-2.0 | https://github.com/openai/openai-python/blob/v3.62.2/LICENSE | 2026-12-02 |
| anthropic (Python SDK) 2.16.0 | Anthropic API calls | Apache-2.0 | https://github.com/anthropics/anthropic-sdk-python/blob/v2.16.0/LICENSE | 2026-12-02 |
| OpenAI `text-embedding-3-small` | embeddings | OpenAI Services Agreement (the customer owns the output) | https://openai.com/policies/services-agreement/ | 2026-12-02 |
| OpenAI `gpt-6-luna` | judge and Ragas model | OpenAI Services Agreement (the customer owns the output) | https://openai.com/policies/services-agreement/ | 2026-12-02 |
| Anthropic `claude-haiku-5-5` | answers and reranker | Anthropic Commercial Terms (the customer owns the outputs) | https://www.anthropic.com/legal/commercial-terms | 2026-12-02 |
| pydantic 2.14.4, pydantic-core 2.50.5, annotated-types 0.8.0, typing-inspection 0.4.5 | settings, question validator | MIT | the LICENSE file in each wheel at the locked version | 2026-12-02 |
| typing-extensions 4.16.0 | needed by pydantic | PSF-2.0 | the LICENSE file in the wheel at the locked version | 2026-12-02 |
| PyYAML 6.0.4 | settings | MIT | the LICENSE file in the wheel at the locked version | 2026-12-02 |
| python-dotenv 1.2.4 | settings | BSD-3-Clause | the LICENSE file in the wheel at the locked version | 2026-12-02 |
| requests 2.34.2, regex 2026.11.30 | needed by tiktoken | Apache-2.0; Apache-2.0 AND CNRI-Python | the LICENSE file in each wheel at the locked version | 2026-12-02 |
| urllib3 2.8.0, charset-normalizer 3.5.3, idna 3.20 | needed by requests | MIT; MIT; BSD-3-Clause | the LICENSE file in each wheel at the locked version | 2026-12-02 |
| certifi 2026.11.20 | needed by requests | MPL-2.0 (we do not change its files) | the LICENSE file in the wheel at the locked version | 2026-12-02 |
| anyio 4.16.0, jiter 0.18.0, docstring-parser 0.18.0, h11 0.16.0, truststore 0.10.5 | needed by the openai and anthropic SDKs | MIT | the LICENSE file in each wheel at the locked version | 2026-12-03 |
| httpx2 2.17.0, httpcore2 2.17.0 | HTTP client of the openai and anthropic SDKs | BSD-3-Clause | the LICENSE file in each wheel at the locked version | 2026-12-03 |
| sniffio 1.3.1 | needed by the openai and anthropic SDKs | MIT OR Apache-2.0 | the LICENSE files in the wheel at the locked version | 2026-12-03 |
| opentelemetry-api 1.45.3 | needed by the anthropic SDK | Apache-2.0 | the LICENSE file in the wheel at the locked version | 2026-12-03 |
| httpx2-jsfetch 1.0 | needed by httpx2 only for Python in a web browser (emscripten) | not checked: uv never installs it on Windows, macOS or Linux | `uv.lock` marker `sys_platform == 'emscripten'` | 2026-12-03 |
| fastapi 0.165.1, annotated-doc 0.0.7 | local API of the app (D-new-app-01) | MIT | the `License-Expression` of each package at the locked version | 2026-12-03 |
| uvicorn 0.55.0, starlette 1.10.0, click 8.5.1 | server of the local app; needed by fastapi and uvicorn | BSD-3-Clause | the `License-Expression` of each package at the locked version | 2026-12-03 |
| httpx 0.29.0, httpcore 1.0.9 | test client of the app tests (development only) | BSD-3-Clause | the `License-Expression` of each package at the locked version | 2026-12-03 |
| uv_build | build backend | MIT OR Apache-2.0 | https://pypi.org/project/uv-build/ | 2026-11-27 |
| pytest, ruff, pre-commit | development tools | MIT | https://pypi.org/project/pytest/ , https://pypi.org/project/ruff/ , https://pypi.org/project/pre-commit/ | 2026-11-27 |

## Known limits

`docs/limits.md` gives the full list. In short: each test set has 40 questions and the development set 34, so one question changes a rate by several points; the same config gives different numbers on two runs; a gain on the development set may not hold on new questions (`fixed-v2`: 0.950 on dev, 0.758 on `test-v2`, `eval/ablation.md` §8.2); the team wrote the questions; the judge is an LLM, checked by hand on one dev run and on the `test-v2` failures, by one person; faithfulness counts facts of the question (the asker's town) as unsupported; the documents are public guidance (a snapshot of 2026-11-29), not legal advice or a company policy; only Great Britain and Northern Ireland, only English.
