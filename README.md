# Region-aware employment RAG

A document assistant over UK employment guidance, built two times: a realistic baseline first, then a fixed version. The result is the measured difference between them on a frozen set of test questions.

The documents are public guidance from two regions with different employment law: Great Britain (GOV.UK) and Northern Ireland (nidirect). A question from a worker in one region must get the rule of that region, with links to the passages that support the answer. When the documents do not answer a question, the assistant must say so.

**Status:** in development. The corpus is frozen (`corpus-v1`). The questions, the pipeline and the results come next. No result is published yet.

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

`ARCHITECTURE.md` gives the module contracts and the data formats. `DECISIONS.md` gives the technical decisions. `TESTS.md` lists the tests.

## Tools and licences

Each tool and model in this table allows commercial use. No tool in this table has an AGPL, GPL or non-commercial licence. The card that adds a library also checks the licence of each package that the library needs. The research is in `docs/research/libraries.md` and `docs/research/api-provider.md`. The vector store is accepted (D-new-libraries-01 in `DECISIONS.md`). The keyword search and the reranker are candidates: cards RAG 7.3 and 7.4 decide them with measured results (D-new-libraries-02 and 03).

| Tool | Use | Licence | Source | Checked |
|---|---|---|---|---|
| numpy 2.4.6 | vector store (exact cosine search) | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | the LICENSE file in the wheel at the locked version (uv locked 2.4.6 for `requires-python >=3.11`) | 2026-12-03 |
| SQLite FTS5 (Python `sqlite3`) | BM25 keyword search | Public domain | https://www.sqlite.org/copyright.html | 2026-12-02 |
| tiktoken 0.14.0 | token counts for the chunker | MIT | https://github.com/openai/tiktoken/blob/0.14.0/LICENSE | 2026-12-02 |
| ragas 0.4.4 | evaluation | Apache-2.0 | https://github.com/vibrantlabsai/ragas/blob/v0.4.4/LICENSE | 2026-12-02 |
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
| anyio 4.16.0, jiter 0.19.0, docstring-parser 0.18.0, h11 0.16.0, truststore 0.10.5 | needed by the openai and anthropic SDKs | MIT | the LICENSE file in each wheel at the locked version | 2026-12-03 |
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
