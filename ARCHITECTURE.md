# ARCHITECTURE

Change this file in the same commit as the code that it describes. Status: the skeleton, the settings loader and the page fetcher exist. Other modules are planned.

## 1. Layout

```
region-aware-employment-rag/
├── README.md  ATTRIBUTION.md  LICENSE  CLAUDE.md  AGENTS.md
├── PLAN.md  DECISIONS.md  ARCHITECTURE.md  TESTS.md
├── pyproject.toml  uv.lock  Makefile  .env.example  .gitignore
├── config/            baseline.yaml, fixed.yaml (+ fix1…fix4 during tuning), ingest.yaml
├── prompts/           baseline.txt, fixed.txt, judge_*.txt
├── data/
│   ├── topics.csv     topic, gb_urls, ni_urls, difference
│   ├── manifest.csv   slug, url, region, title, words, fetched_at, sha256
│   ├── raw/{GB,NI}/   fetched pages and their .meta.json files (git-ignored, D-new-fetcher-01)
│   └── processed/{GB,NI}/   one JSON file for each page
├── questions/         dev.jsonl, test.jsonl, spot-check.md
├── src/ragdemo/
│   ├── settings.py    config and secrets loader
│   ├── ingest/        fetch (§2.3), parse
│   ├── index/         chunk, embed, build
│   ├── retrieve/      vector, bm25, fusion, rerank, region
│   ├── generate/      prompts, structured output
│   ├── pipeline.py    answer()
│   ├── eval/          runner, metrics, tables, compare
│   └── cli.py
├── eval/              frozen.sha256, error-analysis.md, ablation.md, judge-check.md
├── results/{version}/{set}/   outputs.jsonl, scores.jsonl, table.md, table.csv, run.json
├── app/               local API + ask page
├── docs/              interface.md, limits.md, acceptance.md
├── logs/calls.jsonl   (git-ignored)
├── tools/check.py     the check for each test level (§6.1)
└── tests/
```

## 2. Module contracts

### 2.1 Settings (`src/ragdemo/settings.py`)
- Input: a version name (`baseline`, `fix1`…`fix4`, `fixed`). `load(version)` reads `config/<version>.yaml` and the environment variables `OPENAI_API_KEY` and `ANTHROPIC_API_KEY` (from the shell, or from `.env`; the shell value wins).
- Output: one read-only `Settings` object: `version`, `config_path`, `config` (the parameters of §5), and the two keys (not shown in its `repr`).
- Errors: `SettingsError` with the text `settings: <cause>` when the config file is missing, the file is not a mapping, a key is missing or unknown, a value has the wrong type or range, `chunk_overlap_tokens` is not smaller than `chunk_size_tokens`, or an API key is not set.
- Limits: no default for a missing key. Types are strict (`"1000"` is not an integer). The log (logger `ragdemo.settings`, level INFO) gives each parameter as `name=value`, never an API key.

### 2.2 Pipeline interface (`src/ragdemo/pipeline.py`)

```python
answer(question: str, asker_region: str | None = None, version: str = "fixed") -> dict
# returns:
# {"answer": str, "sources": [{"url", "section", "text"}], "cited": [url],
#  "refused": bool, "tokens": int, "cost_usd": float, "latency_ms": int}
```

All versions use this signature. The evaluation and the app use only this function. `docs/interface.md` gives the full contract.

### 2.3 Page fetcher (`src/ragdemo/ingest/fetch.py`)
- Command: `uv run --locked python -m ragdemo.ingest.fetch`. It has no arguments. An argument prints the usage message on stderr and exits with code 2, before any request.
- Input: `data/topics.csv` (columns `gb_urls` and `ni_urls`, URLs separated by `;`, D-new-topics-01) and `config/ingest.yaml` (§5.1). The fetcher does not use `settings.load()` and does not need API keys.
- URL rules: a GB URL starts with `https://www.gov.uk/`. An NI URL starts with `https://www.nidirect.gov.uk/articles/`. A URL with a query or a fragment is not permitted. The slug is the last segment of the URL path, in lowercase words and `-` (D-new-fetcher-04). A URL that is in more than one topic is fetched one time.
- Requests:
  - GB: the Content API, `https://www.gov.uk/api/content/<path>`. The fetcher does not fetch the GOV.UK HTML.
  - GB calendar pages: when the Content API response has `schema_name` `calendar`, the fetcher also gets `<url>.json`, for example `https://www.gov.uk/bank-holidays.json` (D-new-fetcher-02).
  - NI: the HTML page at the URL.
  - Each request sends the `user_agent` from the config. There are `fetch_delay_seconds` between the start of two requests. The fetcher sends one request at a time.
  - The fetcher does not follow a redirect.
- Output: for each page, in `data/raw/<region>/`:
  - `<slug>.json` (GB, the Content API response), `<slug>.calendar.json` (GB calendar pages only), or `<slug>.html` (NI). The fetcher saves the response bytes with no change.
  - `<slug>.meta.json`, written last. `attempts` is the number of tries of all requests of the page (a calendar page has 2 requests):

    ```json
    {"url": "https://www.gov.uk/paternity-pay-leave", "region": "GB", "slug": "paternity-pay-leave",
     "fetched_at": "2026-11-29T15:00:00Z", "attempts": 1,
     "files": [{"name": "paternity-pay-leave.json",
                "source_url": "https://www.gov.uk/api/content/paternity-pay-leave",
                "content_type": "application/json", "bytes": 12345, "sha256": "..."}]}
    ```

  - Each file is written to `<name>.tmp`, then renamed. A stopped run leaves no incomplete file with a final name. The next run writes over an old `.tmp` file.
  - The fetcher does not write `data/manifest.csv`. The step that writes the manifest gets `url`, `region`, `fetched_at` and `sha256` from the `.meta.json` files.
- Skip: when `<slug>.meta.json` exists, the fetcher does not fetch the page again. It first makes sure that each file in `files` exists and has the same `sha256`.
- Content checks, for each response:
  - HTTP status 200.
  - Content type `application/json` (GB) or `text/html` (NI).
  - GB: the JSON can be read. `details` has `body` or `parts`, or `schema_name` is `calendar`.
  - GB calendar file: the JSON can be read, and each top-level value has `division` and a list `events`.
  - NI: the body is not empty.
- Retries (RULES.md §7 exception, owner, 2026-11-29): only after a connection error, a timeout, HTTP 429, or HTTP 5xx. A maximum of `fetch_max_attempts` tries, with `fetch_retry_wait_seconds` between two tries. A connection error includes a DNS or TLS failure and a connection that closes before the full response arrives. Each retry writes a WARNING log line with the module prefix `fetch:`, the URL and the cause. There is no retry for a different error.
- Errors: `FetchError` with the text `fetch: <url or file>: <cause>`. The run stops at the first error, logs the error, and exits with code 1. The pages that are saved before the error stay saved. The fetcher fetches and checks all responses of a page before it writes the first file, so a failed page leaves no file. Errors:
  - `config/ingest.yaml` is missing, is not a mapping, or has a missing, unknown or wrong value;
  - `data/topics.csv` is missing, or it has no `gb_urls` or no `ni_urls` column;
  - a URL that does not agree with the URL rules, or two different URLs with the same slug in one region;
  - HTTP 403, 404, or a different 4xx status (no retry);
  - a redirect (the cause gives the new URL: update `data/topics.csv`);
  - a failed content check;
  - a 429 response with a `Retry-After` value that is not a number of seconds, or that is larger than `fetch_retry_wait_seconds` (no retry);
  - the last try fails after a connection error, a timeout, a 429, or a 5xx;
  - a `.meta.json` file that cannot be read, that is for a different URL, or whose files are missing or have a different `sha256` (to fetch the page again, delete `<slug>.*`).
- Log (logger `ragdemo.ingest.fetch`): at the start, each parameter as `name=value` (INFO). Then one line for each page: `saved` with `requests=N retries=N`, or `skipped` (INFO). One line for each retry (WARNING). At the end: the number of pages saved, skipped, and the number of retries (INFO).
- Limits:
  - The fetcher does not read `robots.txt` during a run. The delay comes from the nidirect `robots.txt` (`Crawl-delay: 10`) [verified, nidirect.gov.uk/robots.txt, 2026-11-29].
  - A page that changed on the site after it was saved is not fetched again.
  - For 44 URLs and 1 calendar file, a run takes a minimum of approximately 8 minutes.
  - The unit tests make no network call outside the laptop. They give the fetcher a fake HTTP function, a fake clock and a fake sleep, and they use small hand-made samples (D-new-fetcher-07). Only the tests of `urllib_get` use an HTTP server on `127.0.0.1`, in the test process.

## 3. Data formats

**Processed page** (`data/processed/{region}/{slug}.json`):

```json
{"url": "...", "title": "...", "region": "GB", "fetched_at": "2026-11-27T10:00:00Z",
 "licence": "OGL-UK-3.0",
 "sections": [{"heading": "...", "level": 2, "text": "..."}]}
```

**Chunk:** `{chunk_id, url, text}` in the baseline. The fixed version adds `title, section, region`. Its text starts with a header, for example `[GB] Holiday entitlement › Calculating leave`.

**Question** (one JSON object on each line of `questions/dev.jsonl` and `questions/test.jsonl`):

```json
{"id": "t-trap-03", "set": "test", "kind": "trap", "asker_region": "NI",
 "question": "I work in Belfast. ...", "gold_answer": "...",
 "gold_sources": ["https://www.nidirect.gov.uk/...#section"],
 "answerable": true, "notes": "GB rule: ..."}
```

`kind` is `single`, `trap`, `multi`, or `unanswerable`. An unanswerable question has `answerable: false`, `gold_answer: "not covered"`, and no gold sources.

## 4. Pipeline versions

| Version | Adds |
|---|---|
| baseline | Fixed chunks of approximately 1,000 tokens, 100 overlap; no metadata; vector top-4; prompt "answer the question"; fixed effort (D-new-setup-10) |
| fix1 | Section-aware chunks (maximum approximately 500 tokens) with a title and region header |
| fix2 | Region metadata; asker region from the parameter, else found in the question; retrieval filtered by region |
| fix3a | BM25 + vector, top-20 each, reciprocal rank fusion (k = 60) |
| fix3b | Reranker on the fused top-20, keep top-4 (top-6 tried for multi-page questions) |
| fix4 | Grounded prompt: numbered sources only, cite each claim [1], exact refusal sentence, state the region; JSON output |
| fixed | The final configuration after the ablation. A fix that does not help is removed and reported. |

## 5. Parameters

Each parameter is in `config/*.yaml`, in this table, and in the startup log.

| Name | Baseline value | Reason |
|---|---|---|
| `chunk_size_tokens` | 1000 | Common default for a first RAG build. |
| `chunk_overlap_tokens` | 100 | Common default for a first RAG build. |
| `top_k` | 4 | Common default for a first RAG build. |
| `embedding_model` | `text-embedding-3-small` | D-new-setup-06: low cost, no shutdown announced, common first-build choice. |
| `answer_model` | `claude-haiku-5-5` | D-new-setup-06: pinned snapshot, lowest cost. |
| `answer_effort` | `medium` | D-new-setup-10: provider default; replaces temperature 0. |
| `answer_max_tokens` | 4096 | D-new-setup-10: thinking counts toward the limit, so leave room. |
| `judge_model` | `gpt-6-luna` | D-new-setup-06: different model family from the answer model, lowest cost. |
| `judge_effort` | `medium` | D-new-setup-10: provider default. |
| `judge_max_tokens` | 2048 | D-new-setup-10: a judge label and a short reason fit. |

### 5.1 Ingest parameters (`config/ingest.yaml`)

| Name | Value | Reason |
|---|---|---|
| `fetch_delay_seconds` | 10 | The nidirect `robots.txt` gives `Crawl-delay: 10`. GOV.UK uses the same delay, because the run time is not important. |
| `fetch_max_attempts` | 3 | Covers a short network or server problem (RULES.md §7 exception, 2026-11-29). |
| `fetch_retry_wait_seconds` | 60 | A longer wait after a 429 or a 5xx gives the server time to recover. |
| `fetch_timeout_seconds` | 30 | The time limit of one request. RULES.md §7 does not permit a hidden timeout. |
| `user_agent` | `region-aware-employment-rag/0.1 (public research demo)` | Gives the project name (card RAG 2.3). No contact details, because the repository is public. |

## 6. Commands (`tools/check.py` and `make` targets)
`install`, `test`, `lint`, `ingest`, `chunk VERSION=`, `index VERSION=`, `ask`, `validate-questions`, `run VERSION= SET=`, `eval VERSION= SET=`, `compare A= B= SET=`, `costs`, `app`.

The `make` targets are optional shortcuts. Each one calls uv directly (D-new-ci-09). The check does not need `make`.

### 6.1 `tools/check.py`
- Command: `uv run --locked python tools/check.py <level>`. It is the same on Linux, macOS and Windows, in bash, sh and `cmd.exe` (D-new-ci-08). `uv run --locked` syncs the environment from `uv.lock` first.
- Input: one argument, the test level: `unit`, `model`, `sim`, or `all`.
- Steps, in this order: `ruff check .`, `ruff format --check .`, then pytest for the level. `unit` selects the tests without the `model` and `sim` markers. `model` and `sim` select their marker. `all` selects every test. Each step runs with the Python of the project environment (`python -m ruff`, `python -m pytest`).
- Output: the result on the screen and in `test-results/<level>-<UTC time>.txt` (in the project folder, git-ignored). Each step starts with a `$ <step>` line. The last line gives the exit code and the file path.
- Errors: no argument, a wrong argument or more than one argument prints the usage message on stderr and exits with code 2, before any step. The first step that fails stops the check, and the check exits with the exit code of that step (D-new-ci-10).
- Limits: `model` and `sim` exit with code 5 ("no tests collected") until tests of that level exist. The output of a step shows when the step ends, not while it runs. It needs uv 0.13.9 or newer (`[tool.uv] required-version` in `pyproject.toml`).

### 6.2 Checks on each commit and each push
- pre-commit (`.pre-commit-config.yaml`): `ruff check`, `ruff format`, and `gitleaks` on the staged files. Install it one time: `uv run pre-commit install`.
- CI: the company `check` workflow installs uv at the pinned `UV_VERSION` with the official installer (because the repository has a `uv.lock`, D-new-ci-11), then runs `check` from `.claude/claude-files.json`: `uv run --locked python tools/check.py unit`. It also scans the full history with gitleaks. CI makes no API call.
- Laptops: the company build-check hook runs the same `check` at the end of each agent turn when the working tree has changes.

## 7. Git tags

| Tag | When |
|---|---|
| `corpus-v1` | Processed documents frozen |
| `test-set-frozen` | Test questions frozen, before any run on the test set |
| `baseline-v1` | Baseline code, before its test run |
| `fixed-v1` | Final configuration, before its test run |

The runner refuses a test run when `questions/test.jsonl` does not agree with `eval/frozen.sha256`. It refuses a second test run of the same version unless forced, and it logs the forced run.
