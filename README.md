# Region-aware employment RAG

A document assistant over UK employment guidance, built two times: a realistic baseline first, then a fixed version. The result is the measured difference between them on a frozen set of test questions.

The documents are public guidance from two regions with different employment law: Great Britain (GOV.UK) and Northern Ireland (nidirect). A question from a worker in one region must get the rule of that region, with links to the passages that support the answer. When the documents do not answer a question, the assistant must say so.

**Status:** in development. The corpus is frozen (`corpus-v1`), the test questions are frozen, and the baseline pipeline and its evaluation run on the development questions. The fixed version and the results come next. No result is published yet.

## Corpus (`corpus-v1`)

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

## Development

Requirements: [uv](https://docs.astral.sh/uv/) 0.13.9 or newer.

```bash
uv sync --locked                                # install the locked dependencies
uv run --locked python tools/check.py unit     # lint, format check and unit tests
uv run --locked python -m ragdemo.eval.questions dev   # check the question set (add test when it exists)
uv run --locked uvicorn ragdemo.app:create --factory --host 127.0.0.1   # the local ask page (make app); real API calls
```

The local app opens at `http://127.0.0.1:8000`. It needs `.env` and the indexes of `baseline` and `fixed` (`make chunk` and `make index` for each version). `docs/interface.md` gives the HTTP interface.

Evaluation (real API calls; saved answers and cached judge replies are not paid for again):

```bash
make eval VERSION=baseline SET=dev               # run, score, and write results/baseline/dev/table.md and table.csv
make compare A=baseline B=fixed SET=dev          # write results/compare/baseline_vs_fixed_dev.md and .csv
```

The table gives each metric for all questions and for each kind of question. The development set has 15 questions: 5 single-page, 4 trap (the rule differs between the regions), 3 multi-page and 3 unanswerable. A mean of a group of 3 or 4 questions has a large spread.

The judge labels were checked by hand on the baseline dev run (card RAG 5.9). They agree with the hand labels on 25 of 31 labels (81%) in a blind first pass. The target is 80% or more. `eval/judge-check.md` gives the method, the reviewed result and each difference.

`ARCHITECTURE.md` gives the module contracts and the data formats. `DECISIONS.md` gives the technical decisions. `TESTS.md` lists the tests.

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

## Attribution

Contains public sector information licensed under the Open Government Licence v3.0.

The sources, the licence and the changes that we made to the text are in [ATTRIBUTION.md](ATTRIBUTION.md). This project is not endorsed by GOV.UK, nidirect or any government body.
