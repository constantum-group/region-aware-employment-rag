# Region-aware RAG: an HR-policy assistant that gives the right region's rule, cites it, and says when it doesn't know

A document assistant over UK employment guidance, built two times: first a realistic baseline, then a fixed version. This repository gives the code, the measured difference between the two versions on questions that were frozen before any tuning, and every failed answer.

**Video (2:45):** https://youtu.be/jZ5Odl0Xi_8

## The problem

Great Britain and Northern Ireland have different employment law. The redundancy pay cap, the right to ask for flexible working and paternity leave all differ. A company that puts a chatbot on its HR policies has the same problem when its rules differ by country, region or team. A typical first build fails in two ways:

- It gives the rule of the **wrong region**, because the other region's page is about the same topic and uses the same words.
- It **answers questions that the documents don't cover**, with general advice that is in none of its sources.

## The result

40 new test questions (`test-v2`), written and frozen before the fixed version was tuned. One run of each version. Labels by an LLM judge. Source: [`results/compare/baseline_vs_fixed-v2_test-v2.md`](results/compare/baseline_vs_fixed-v2_test-v2.md).

| | Baseline | Fixed version (`fixed-v2`) |
| --- | --- | --- |
| Wrong-region answers (10 trap questions) | 4 of 10 | **0 of 10** |
| Questions the documents don't cover, refused (7) | 0 of 7 | **7 of 7** |
| Answerable questions refused by mistake (33) | 0 of 33 | **0 of 33** |
| Answers with a link to their source (33) | 0 of 33 | **33 of 33** |
| Citations that support their claim | none | 180 of 211 |
| Correctness (judge; 1 correct, 0.5 partial, 0 wrong) | 0.712 | 0.758 |
| Correctness after a hand check of the failures | — | 0.864 |
| Faithfulness to the sources (Ragas) | 0.700 | 0.784 |
| Time to the first words, median | 4.1 s | 1.5 s |
| Time to the full answer, 95th percentile | 10.1 s | 4.1 s |
| Cost for each question | USD 0.0009 | USD 0.0077 |

- The fixed version never gave the other region's rule, refused every question the documents don't cover, and refused no question they do cover.
- The hand check found 3 answers that the judge marked wrong but that are correct: each adds a true detail from its cited source ([`eval/judge-check.md`](eval/judge-check.md), section "test-v2").
- An earlier fixed version (`fixed`) is about 10 times cheaper and slower (full answer, 95th percentile: 9.3 s): [`results/compare/fixed_vs_fixed-v2_test-v2.md`](results/compare/fixed_vs_fixed-v2_test-v2.md). On the first test set (`test`), `fixed` against the baseline is in [`results/comparison.md`](results/comparison.md).

### One failure that remains

A worker earns £900 a week and asks about redundancy pay after 10 years. The fixed version's answer first says the total is **£9,000**. The next sentences apply the weekly cap of £751 and give the correct **£7,510**. The answer model has no thinking step, so it can write a total before it calculates it. This and each other failed answer, with its cause, is in [`docs/limits.md`](docs/limits.md) §2 and §4.

## What was built

```mermaid
flowchart LR
  P["GOV.UK (GB) and nidirect (NI)<br/>employment guidance<br/>44 pages, frozen snapshot"]

  subgraph Base["Baseline: a realistic first build"]
    B1["Chunks of about 1,000 tokens"] --> B2["Vector search, top 4"]
    B2 --> B3["Claude Haiku 5.5<br/>prompt: answer the question"]
  end

  subgraph Fix["Fixed version (fixed-v2)"]
    F1["One chunk for each section<br/>header: region + page title"]
    Q["Question + asker region<br/>or a town named in the question"] --> F2["Region filter:<br/>only the asker's region"]
    F1 --> F2
    F2 --> F3["Keyword search top 20<br/>+ vector search top 20<br/>fused, top 8"]
    F3 --> F4["Claude Sonnet 5.5, no thinking step<br/>numbered sources only"]
    F4 --> F5{"Do the sources<br/>answer it?"}
    F5 -- yes --> F6["Answer with a link<br/>on each claim"]
    F5 -- no --> F7["This isn't covered<br/>by these documents."]
  end

  P --> B1
  P --> F1

  subgraph Eval["Evaluation"]
    E1["Frozen test questions<br/>with gold answers"] --> E2["One run of each version<br/>answers, cost, time saved"]
    E2 --> E3["LLM judge, checked by hand<br/>Ragas faithfulness<br/>retrieval hit, region, refusal"]
    E3 --> E4["Before-and-after tables<br/>failures included"]
  end

  B3 --> E2
  F6 --> E2
  F7 --> E2
```

In short, the fixed version:

1. splits each page at its headings, and puts the region and the page title on each part;
2. finds the asker's region (from the app, or from a town in the question) and searches only that region's pages;
3. combines keyword search and vector search;
4. answers only from numbered sources, with a link on each claim, or says exactly: "This isn't covered by these documents."

Each step was added one at a time and measured on development questions only. [`docs/architecture.md`](docs/architecture.md) gives each step with its measured reason, the versions that were tried and not kept, the same steps in LangChain and common vector stores, and the models.

## How it was evaluated

[`docs/evaluation.md`](docs/evaluation.md) gives the method. In short:

- Each question has a gold answer and a gold source. Four kinds: one page, two or more pages, trap (the rule differs between the regions), and not covered by the documents.
- The test questions were committed and their hash recorded before any version ran on them. Each version ran on them exactly one time.
- An LLM judge from a different model family scored each answer against the gold answer. Its labels were checked by hand.

The questions and their gold answers are in [`questions/`](questions/).

## Run it yourself

Requirements: [uv](https://docs.astral.sh/uv/) 0.13.9 or newer, and `make` (on Windows, Git Bash). The answers, the index and the evaluation need an OpenAI and an Anthropic API key.

```bash
uv sync --locked
uv run --locked python tools/check.py unit       # lint, format check and unit tests; no API key
cp .env.example .env                              # then put in OPENAI_API_KEY and ANTHROPIC_API_KEY

make chunk VERSION=fixed-v2                       # the corpus is in the repository: no make ingest
make context VERSION=fixed-v2                     # the search lines are in the repository: no API call
make index VERSION=fixed-v2                       # real API calls (embeddings)
make ask QUESTION="How long is my rest break?" REGION=NI VERSION=fixed-v2
```

- **The app:** make the index of `baseline` and `fixed` in the same way (`make chunk` and `make index`), then `make app` and open http://127.0.0.1:8000. The page shows `fixed-v2` first, and can show `baseline` and `fixed-v2` side by side. It streams the answer: the sources first, then the text while the model writes it.
- **The evaluation:** `make eval VERSION=<version> SET=dev` scores the saved answers, and `make compare A=<a> B=<b> SET=<set>` writes a comparison to `results/compare/`. The judge replies are not in the repository, so a new clone pays for the judge again (about USD 0.37 for `baseline` on dev). The test sets are frozen: each version runs on them only one time.
- **More:** `make costs` prints the API calls and their cost. [`docs/interface.md`](docs/interface.md) gives the `answer()` and HTTP interfaces, [`docs/production.md`](docs/production.md) what a production system needs in addition. [`ARCHITECTURE.md`](ARCHITECTURE.md) gives the module contracts, [`DECISIONS.md`](DECISIONS.md) the technical decisions and [`TESTS.md`](TESTS.md) the tests.

## Repository layout

| Folder | Content |
| --- | --- |
| `src/ragdemo/` | The pipeline: ingest, index, retrieve, generate, eval, the app API |
| `config/`, `prompts/` | One config file for each version (`baseline`, `fix1` … `fix10`, `fixed`, `fixed-v2`) and the prompts |
| `data/` | The corpus `corpus-v1`: topics, processed pages, manifest, search lines |
| `questions/` | The development and test questions with their gold answers |
| `results/` | The saved answers, scores and tables of each run; `results/compare/` the comparisons |
| `eval/` | Error analysis, ablation, judge check, test-set hashes |
| `docs/` | Architecture, evaluation, limits, interface, production notes, research |
| `app/` | The local ask page |
| `tests/`, `tools/` | The tests and the check command |

## Limits

[`docs/limits.md`](docs/limits.md) gives each limit. The most important: each test set has 40 questions, so one answer moves a rate by several points; the team wrote the questions; the judge is an LLM, checked by one person; a gain on the development questions did not fully hold on new questions (`fixed-v2`: 0.950 on dev, 0.758 on `test-v2`); the documents are public guidance (a snapshot of 2026-11-29), not legal advice or a company policy; only Great Britain and Northern Ireland, only English.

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

Each tool and model in this table allows commercial use. No package in this table has an AGPL or non-commercial licence, and no package has a GPL licence as its own licence. Two wheels include compiled libraries whose licence files name GPL or LGPL: scipy includes libgfortran (GPL-3.0-or-later WITH GCC-exception-3.1, which permits use by programs under other licences) and libquadmath (LGPL-2.1-or-later), both linked dynamically; pillow includes FreeType (the FreeType License or GPLv2, at the user's choice) and liblzma of XZ Utils (public domain; the GPL and LGPL texts in its notice are for other parts of XZ Utils). This project does not distribute these wheels: uv installs them on the computer of each user. The card that adds a library also checks the licence of each package that the library needs. The research is in `docs/research/libraries.md` and `docs/research/api-provider.md`; the decisions are D-new-libraries-01 to 03 in `DECISIONS.md`.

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
| Anthropic `claude-haiku-5-5` | answers of `baseline` and `fixed`; search lines of `fixed-v2`; reranker (`fix3b` only) | Anthropic Commercial Terms (the customer owns the outputs) | https://www.anthropic.com/legal/commercial-terms | 2026-12-02 |
| Anthropic `claude-sonnet-5-5` | answers of `fixed-v2` | Anthropic Commercial Terms (the customer owns the outputs) | https://www.anthropic.com/legal/commercial-terms | 2026-12-08 |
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
