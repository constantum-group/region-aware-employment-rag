# ARCHITECTURE

Change this file in the same commit as the code that it describes. Status: the skeleton and the settings loader exist. Other modules are planned.

## 1. Layout

```
region-aware-employment-rag/
├── README.md  ATTRIBUTION.md  LICENSE  CLAUDE.md  AGENTS.md
├── PLAN.md  DECISIONS.md  ARCHITECTURE.md  TESTS.md
├── pyproject.toml  uv.lock  Makefile  .env.example  .gitignore
├── config/            baseline.yaml, fixed.yaml (+ fix1…fix4 during tuning)
├── prompts/           baseline.txt, fixed.txt, judge_*.txt
├── data/
│   ├── topics.csv     topic, gb_urls, ni_urls, difference
│   ├── manifest.csv   slug, url, region, title, words, fetched_at, sha256
│   ├── raw/{GB,NI}/   fetched pages
│   └── processed/{GB,NI}/   one JSON file for each page
├── questions/         dev.jsonl, test.jsonl, spot-check.md
├── src/ragdemo/
│   ├── settings.py    config and secrets loader
│   ├── ingest/        fetch, parse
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

## 6. Commands (`make` targets)
`install`, `test`, `lint`, `ingest`, `chunk VERSION=`, `index VERSION=`, `ask`, `validate-questions`, `run VERSION= SET=`, `eval VERSION= SET=`, `compare A= B= SET=`, `costs`, `app`.

`make` variables: `UV` (the uv command, default `uv`; CI sets a pinned `pipx run`, D-new-ci-01) and `PYTEST_ARGS` (extra pytest arguments, default empty).

### 6.1 `check.sh`
- Input: one argument, the test level: `unit`, `model`, `sim`, or `all`.
- Steps: `make lint`, then `make test` for the level. `unit` selects the tests without the `model` and `sim` markers. `model` and `sim` select their marker. `all` selects every test.
- Output: the result on the screen and in `test-results/<level>-<UTC time>.txt` (in the current folder, git-ignored). The last line of the file gives the exit code.
- Errors: no argument or a wrong argument stops with the usage message and exit code 2. The exit code is not zero when the lint or a test fails.
- Limits: `model` and `sim` fail until tests of that level exist (pytest exit code 5, "no tests collected"; `make` then stops with exit code 2). It needs `bash` and `make` on PATH.

### 6.2 Checks on each commit and each push
- pre-commit (`.pre-commit-config.yaml`): `ruff check`, `ruff format`, and `gitleaks` on the staged files. Install it one time: `uv run pre-commit install`.
- CI: the company `check` workflow runs `check` from `.claude/claude-files.json`: it sets `UV` to `pipx run --spec uv==0.13.9 uv` (the runner has no uv), then runs `make install` and `bash check.sh unit`. It also scans the full history with gitleaks. CI makes no API call.

## 7. Git tags

| Tag | When |
|---|---|
| `corpus-v1` | Processed documents frozen |
| `test-set-frozen` | Test questions frozen, before any run on the test set |
| `baseline-v1` | Baseline code, before its test run |
| `fixed-v1` | Final configuration, before its test run |

The runner refuses a test run when `questions/test.jsonl` does not agree with `eval/frozen.sha256`. It refuses a second test run of the same version unless forced, and it logs the forced run.
