# ARCHITECTURE

Change this file in the same commit as the code that it describes. Status: the skeleton, the settings loader, the shared helpers, the raw page store, the topic list reader, the page fetcher, the page parser, the corpus manifest writer, the call log, the question set validator, the freeze check, the baseline chunker, the `answer()` contract (§2.2), the eval runner (§2.12), the baseline index (§2.13), the baseline retrieval (§2.14), the baseline answer (§2.15) and the pipeline with its command line (§2.16), the retrieval hit metric (§2.17), the score command (§2.18), the judge (§2.19) and the local app (§2.25, §2.26) exist. `corpus-v1` is the frozen corpus (§7). Other modules are planned.

## 1. Layout

```
region-aware-employment-rag/
├── README.md  ATTRIBUTION.md  LICENSE  CLAUDE.md  AGENTS.md
├── PLAN.md  DECISIONS.md  ARCHITECTURE.md  TESTS.md
├── pyproject.toml  uv.lock  Makefile  .env.example  .gitignore
├── config/            baseline.yaml, fixed.yaml (= fix7, frozen at tag fixed-v1; + fix1…fix7 and fix9a, fix9b, fix10 of the ablation), fixed-v2.yaml (= fix10, tag fixed-v2), ingest.yaml, questions.yaml, eval.yaml, app.yaml (§5.6)
├── prompts/           baseline.txt (§2.15), fixed.txt (§2.34), grounded-v2.txt (§2.35), grounded-v3.txt (§2.36), grounded-v4.txt (§2.38), judge_correctness.txt, judge_refusal.txt, judge_region.txt (§2.19)
├── data/
│   ├── topics.csv     topic, gb_urls, ni_urls, difference
│   ├── manifest.csv   slug, url, region, title, words, fetched_at, raw_sha256, processed_sha256 (§2.6, §3)
│   ├── raw/{GB,NI}/   fetched pages and their .meta.json files (git-ignored, D-new-fetcher-01)
│   ├── processed/{GB,NI}/   one JSON file for each page (§2.4, §3)
│   ├── context/             <context_model>.jsonl: the search line of each chunk (§2.40); committed
│   └── index/{version}/     chunks.jsonl (§2.11), vectors.npy and index.json (§2.13); git-ignored, made again with `make chunk` and `make index`
├── questions/         dev.jsonl, test.jsonl, spot-check.md
├── src/ragdemo/
│   ├── files.py       shared file helpers (§2.5)
│   ├── command.py     shared command entry point (§2.5)
│   ├── settings.py    config and secrets loader
│   ├── costs.py       API call log and total spend (§2.7)
│   ├── contract.py    the answer() contract: input check, result check (§2.2)
│   ├── ingest/        raw and topics (§2.5), fetch (§2.3), parse (§2.4), manifest (§2.6)
│   ├── index/         chunk (§2.11), embed (§2.13), context (§2.40)
│   ├── retrieve/      vector (§2.14), bm25, fusion, rerank, region
│   ├── generate/      baseline (§2.15), structured output
│   ├── pipeline.py    answer() (§2.2, §2.16); run() and answer_stream() for the app (§2.37)
│   ├── retry.py       the retries of the app (§2.37)
│   ├── eval/          questions (§2.8), spot_check (§2.9), frozen (§2.10), runner (§2.12), hit (§2.17), score (§2.18), judge and judge_client (§2.19), metrics, tables, compare
│   ├── cli.py         ragdemo ask (§2.16)
│   ├── showcase.py    the public showcase command (§2.41)
│   └── app.py         local API: POST /ask, POST /ask/stream, GET /pages, GET /health, GET / (§2.25, §2.37)
├── eval/              frozen.sha256, error-analysis.md, ablation.md, judge-check.md
├── results/{version}/{set}/   outputs.jsonl, scores.jsonl, table.md, table.csv, run.json
├── app/               index.html: the ask page (§2.26)
├── docs/              interface.md, limits.md, acceptance.md, production.md (card RAG 9.5)
├── showcase/          README.md, architecture.md, evaluation.md, ATTRIBUTION.md: the hand-written text of the public showcase (§2.41)
├── logs/calls.jsonl   (git-ignored)
├── cache/embeddings/  one .npy file for each embedded text (git-ignored, §2.13)
├── cache/judge/       one .txt file for each judge reply (git-ignored, §2.19)
├── tools/check.py     the check for each test level (§6.1)
└── tests/
```

## 2. Module contracts

### 2.1 Settings (`src/ragdemo/settings.py`)
- Input: a version name (`baseline`, `fix1`…`fix4`, `fixed`). `load(version)` reads `config/<version>.yaml` and the environment variables `OPENAI_API_KEY` and `ANTHROPIC_API_KEY` (from the shell, or from `.env`; the shell value wins).
- Output: one read-only `Settings` object: `version`, `config_path`, `config` (the parameters of §5), and the two keys (not shown in its `repr`).
- `load_config(version)` reads, checks and logs only `config/<version>.yaml` and gives the `PipelineConfig`. It needs no API key. `load` uses it. A program that makes no API call (the chunker, §2.11) uses it.
- `api_key(name)` gives one API key from the environment (or `.env`), or raises `SettingsError` `settings: environment variable not set: <name>`. The judge (§2.19) uses it, because it has no version config and needs only `OPENAI_API_KEY`.
- Errors: `SettingsError` with the text `settings: <cause>` when the config file is missing, the file is not a mapping, a key is missing or unknown, a value has the wrong type or range, `chunk_overlap_tokens` is not smaller than `chunk_size_tokens`, or an API key is not set.
- Limits: no default for a missing key. Types are strict (`"1000"` is not an integer). The log (logger `ragdemo.settings`, level INFO) gives each parameter as `name=value`, never an API key.

### 2.2 Pipeline interface (`src/ragdemo/pipeline.py`)

```python
answer(question: str, asker_region: str | None = None, version: str = "fixed") -> dict
# returns:
# {"answer": str, "sources": [{"url", "section", "text"}], "cited": [url],
#  "refused": bool, "tokens": int, "cost_usd": float, "latency_ms": int}
```

All versions use this signature. The evaluation uses only this function. D-new-eval-01 (ACCEPTED). The app also uses `answer_stream()` (§2.37, PLAN.md R-17, D-new-app-07): the same inputs, input check, steps and result, given as events. The shared code is `src/ragdemo/contract.py`. `docs/interface.md` (card RAG 4.6) gives the same contract for the users of the app and refers to this section.

**Contract check:** `check_answer_function(answer, version)` is the check that each implementation must pass. It checks the signature (the names and the defaults above). It calls `answer()` 5 times: with `GB`, `NI` and `None`, with the defaults, and with an unanswerable question. It checks each result with `check_result`. Then it checks that each wrong input of `WRONG_INPUTS` raises `AnswerInputError` with the correct text. A problem raises `ContractError`. The two check questions are not test-set text. `tests/test_answer_contract.py` runs the check: on the fake pipeline at the unit level (T-contract-01), and on the real pipeline at the model level (T-contract-02, 10 answers).

**Inputs.** `answer()` checks them first with `check_answer_inputs(question, asker_region, version)`. It does this before it reads a setting or calls an API.
- `question`: a `str` that is not empty and not only white space.
- `asker_region`: `"GB"`, `"NI"` or `None` (no region given). Case is important: `"gb"` is wrong.
- `version`: a name that has a file `config/<version>.yaml` (`baseline`, `fix1` … `fix4`, `fixed`). The default is `"fixed"`.

**Result.** A `dict` with exactly these 7 keys. Types are strict: `True` is not an `int`, `"900"` is not an `int`, a `tuple` is not a `list`. `check_result(result)` checks the result and returns a read-only `AnswerResult`.

| Key | Type | Meaning |
|---|---|---|
| `answer` | `str`, not empty | The answer text. A refusal is exactly `REFUSAL_TEXT`: `This isn't covered by these documents.` (R-02). |
| `sources` | `list` of `{"url": str, "section": str, "text": str}`, exactly these 3 keys | The passages that the answer model got, in the order of the prompt. The list can be empty. `url`: the URL of the page or guide part (the section `url` of §3). It is not empty. `section`: the gold-source form `<section url>#<anchor>` (D-new-parser-11) when the version knows the section. Else `""` (the baseline has no section metadata). A `section` that is not `""` starts with its `url` and `#`. `text`: the exact passage text that the model got. It is not empty. |
| `cited` | `list` of `str` | The URLs that the answer cites, in the order of the first citation. Each URL is in the list one time and is not empty. A URL that is not in `sources` can be in the list. The pipeline does not remove it, and the citation metrics count it as wrong. The baseline can give `[]`. |
| `refused` | `bool` | `True` only when `answer` is `REFUSAL_TEXT`. Then `cited` is `[]`. This key shows R-02 (the exact sentence) only. A refusal in other words (for example, from the baseline) has `refused` `False`. The refusal metric uses the judge label "refusal in effect" for it (D-new-eval-04). |
| `tokens` | `int` ≥ 0 | The input and output tokens of all API calls of this answer (the question embedding, the answer, the rerank). |
| `cost_usd` | finite `float` ≥ 0 (an `int` is also correct) | The sum of the `cost_usd` of these calls in the call log (§2.7). |
| `latency_ms` | `int` ≥ 0 | The time of the `answer()` call that made the answer. |

A cached answer (brief rule 7) returns the stored result of the call that made it, with the same `tokens`, `cost_usd` and `latency_ms`. It adds no line to the call log.

**Errors:**
- `AnswerInputError` (a `ValueError`) with the text `pipeline: <cause>`. The text names the pipeline, because the pipeline is the caller of `check_answer_inputs` (the same method as §2.5). Causes: an empty or blank question; a region that is not `"GB"`, `"NI"` or `None`; an empty version; a version with no `config/<version>.yaml`. It comes before any API call.
- Each other error (settings §2.1, call log §2.7, an API error) goes to the caller with no change. There is no retry (RULES.md §7, D-new-libraries-06), no `except` that hides an error, and no partial result. Only `answer_stream()` with a `Retry` retries (`POST /ask/stream`, §2.37); `answer()` and `POST /ask` never do.
- `ContractError` with the text `contract: <each problem>`. `check_result` and `check_answer_function` raise it; `answer()` does not. The runner calls `check_result` on each result and stops on this error.

**Limits:** the contract does not check that an answer is correct, that a citation supports a claim, or that a source is in `corpus-v1`. The metrics do these checks (milestone 5). The contract check cannot see whether a real `answer()` made an API call before an input error. Only the fake pipeline shows this (T-contract-01). The contract check cannot make a version refuse: it checks only that a refusal has the correct form.

### 2.3 Page fetcher (`src/ragdemo/ingest/fetch.py`)
- Command: `uv run --locked python -m ragdemo.ingest.fetch`. It has no arguments. An argument prints the usage message on stderr and exits with code 2, before any request.
- Input: `data/topics.csv`, read with `load_topics` (§2.5; columns `topic`, `gb_urls` and `ni_urls`, URLs separated by `;`, D-new-topics-01) and `config/ingest.yaml` (§5.1). The fetcher does not use `settings.load()` and does not need API keys.
- URL rules: a GB URL starts with `https://www.gov.uk/`. An NI URL starts with `https://www.nidirect.gov.uk/articles/`. A URL with a query or a fragment is not permitted. The slug is the last segment of the URL path, in lowercase words and `-` (D-new-fetcher-04). A URL that is in more than one topic is fetched one time.
- Requests:
  - GB: the Content API, `https://www.gov.uk/api/content/<path>`. The fetcher does not fetch the GOV.UK HTML.
  - GB calendar pages: when the Content API response has `schema_name` `calendar`, the fetcher also gets `<url>.json`, for example `https://www.gov.uk/bank-holidays.json` (D-new-fetcher-02).
  - NI: the HTML page at the URL.
  - Each request sends the `user_agent` from the config. There are `fetch_delay_seconds` between the start of two requests. The fetcher sends one request at a time.
  - The fetcher does not follow a redirect.
- Output: for each page, in `data/raw/<region>/`:
  - `<slug>.json` (GB, the Content API response), `<slug>.calendar.json` (GB calendar pages only), or `<slug>.html` (NI). The fetcher saves the response bytes with no change.
  - `<slug>.meta.json`, written last by the raw page store (§2.5). `attempts` is the number of tries of all requests of the page (a calendar page has 2 requests):

    ```json
    {"url": "https://www.gov.uk/paternity-pay-leave", "region": "GB", "slug": "paternity-pay-leave",
     "fetched_at": "2026-11-29T15:00:00Z", "attempts": 1,
     "files": [{"name": "paternity-pay-leave.json",
                "source_url": "https://www.gov.uk/api/content/paternity-pay-leave",
                "content_type": "application/json", "bytes": 12345, "sha256": "..."}]}
    ```

  - Each file is written to `<name>.tmp`, then renamed. A stopped run leaves no incomplete file with a final name. The next run writes over an old `.tmp` file.
  - The fetcher does not write `data/manifest.csv`. The step that writes the manifest gets `url`, `region`, `fetched_at` and `sha256` from the `.meta.json` files.
- Skip: when `<slug>.meta.json` exists, the fetcher does not fetch the page again. It first loads the page with the raw page store (§2.5), which makes sure that each file in `files` exists and has the same `sha256`, and it makes sure that the `url` is the same.
- Content checks, for each response:
  - HTTP status 200.
  - Content type `application/json` (GB) or `text/html` (NI).
  - GB: the JSON can be read. `details` has `body` or `parts`, or `schema_name` is `calendar`.
  - GB calendar file: the JSON can be read, and each top-level value has `division` and a list `events`.
  - NI: the body is not empty.
- Retries (RULES.md §7 exception, owner, 2026-11-29): only after a connection error, a timeout, HTTP 429, or HTTP 5xx. A maximum of `fetch_max_attempts` tries, with `fetch_retry_wait_seconds` between two tries. A connection error includes a DNS or TLS failure and a connection that closes before the full response arrives. Each retry writes a WARNING log line with the module prefix `fetch:`, the URL and the cause. There is no retry for a different error.
- Errors: `FetchError` with the text `fetch: <url or file>: <cause>`. The run stops at the first error, logs the error, and exits with code 1. The pages that are saved before the error stay saved. The fetcher fetches and checks all responses of a page before it writes the first file, so a failed page leaves no file. Errors:
  - `config/ingest.yaml` is missing, is not a mapping, or has a missing, unknown or wrong value;
  - `data/topics.csv` is missing, or it has no `topic`, no `gb_urls` or no `ni_urls` column;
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

### 2.4 Page parser (`src/ragdemo/ingest/parse.py`)
- Command: `uv run --locked python -m ragdemo.ingest.parse`, through the shared entry point (§2.5). It has no arguments and no parameters: the removal rules, the calendar divisions and the licence are rules of this contract, not settings. An argument prints the usage message on stderr and exits with code 2.
- Input: the raw pages of the fetcher (§2.3): each `<slug>.meta.json` in `data/raw/GB/` and `data/raw/NI/`, loaded and checked with the raw page store (§2.5). The parser does not use the network, `data/topics.csv` or `settings.load()`.
- Main content:
  - GB, a guide (`details.parts`): each part, in order. GB, a different page (`details.body`): the body. Both are HTML strings.
  - GB, a calendar page (`schema_name` `calendar`, D-new-fetcher-02): `<slug>.calendar.json`, the divisions `england-and-wales` and `scotland` only (D-new-parser-03).
  - NI: the HTML between `<article id="main-article">` and its `</article>`. The `h1` is the page title.
- Removed from the main content: `script`, `style`, `svg`, `img`, `picture`, `noscript`, `iframe`, `form`, `button`; each element (and its children) with the class `visually-hidden`, `social-sharing`, `page-footer-text` (nidirect "For employers" links), `contact` or `address` (GOV.UK contact boxes, D-new-parser-04) or `govuk-button`; the nidirect related-links sections "More useful links" and "Useful links" (D-new-parser-10). An end tag closes each open element inside it that has no end tag (for example an unclosed `<p>`), as a browser does. Navigation, cookie banners, feedback forms, the related-content sidebar and the footer are outside the main content.
- Sections:
  - Each page or guide part starts a level-1 section, except a calendar page (below). Its heading is the part title (GB guide), the page title (GB, other pages) or the `h1` text (NI). Its text is the text before the first `h2`.
  - Each `h2` starts a level-2 section and each `h3` a level-3 section. `h4` to `h6` are lines of text.
  - A calendar page has one level-2 section for each division: "England and Wales" and "Scotland". Each event is one line: `<date>: <title>`, then `(<notes>)` when the event has notes.
  - A section can have no text (for example a guide part that starts with an `h2`). The parser keeps it, so that the order of the headings stays complete.
  - Section `url` (D-new-parser-02): the URL of the guide part (`<guide URL>/<part slug>`); the first part of a guide and each other page use the page URL.
  - Section `anchor` (D-new-parser-11): made from the heading by the rule of the GOV.UK heading ids: lowercase; only `a-z`, `0-9`, spaces and hyphens stay; the spaces at the start and the end are removed; each character before the first letter is removed; a space becomes a hyphen. In one section URL, the second section with the same anchor gets `-1`, the third `-2`. When the heading has an `id` on the page (the GOV.UK `h2` and `h3`), the anchor must be equal to it (option A of D-new-parser-11, where it is possible). `<section url>#<anchor>` is the gold source form of the questions (card RAG 3.1); it names one section.
- Text: one block (paragraph, heading, list item, table row) is one line. A list item starts with `- `, or with `1. `, `2. ` in a numbered list. A table row is its cells with ` | ` between them; two paragraphs in one cell have `; ` between them. Spaces and non-breaking spaces become one space. Link texts stay; link targets are not kept.
- Licence (card RAG 2.5): each page gets `licence` `OGL-UK-3.0` (§3). A page whose headings or text have `©` or the word `copyright` stops the run, because it can hold third-party material.
- Output: `data/processed/<region>/<slug>.json` (§3), UTF-8, with an indent of 2 and a newline at the end. Each file is written to `<name>.tmp`, then renamed. The parser writes each file again at each run; the same raw files give the same bytes.
- Errors: `ParseError` with the text `parse: <file or region/slug>: <cause>`. The run stops at the first error, logs it and exits with code 1. Files written before the error stay. Errors:
  - a region folder with no `.meta.json` files;
  - a page that the raw page store refuses (§2.5); the text is `parse: <region>/<slug>: <cause of the store>`;
  - a GB file with no `title`, or with no `details.body` and no `details.parts`; a calendar file with no division `england-and-wales` or `scotland`;
  - an NI file with no or more than one `<article id="main-article">`, a main article with no end or no `h1`;
  - a removed element (for example a contact box) with no end tag before the end of the main content, because the rest of the page would be lost;
  - a raw file with an unexpected form (a missing key, a wrong type, or text that is not UTF-8), or a parser bug: the text gives the Python error;
  - a page with no text in all its sections;
  - a heading that gives no anchor (for example `2026`), two sections with the same URL and anchor, or an anchor that is not equal to the `id` of its heading on the page (D-new-parser-11);
  - a copyright notice in the content;
  - a file in `data/processed/<region>/` with no raw page of the same slug (delete the file).
- Log (logger `ragdemo.ingest.parse`): one line for each page, `parse: <region>/<slug>: N sections, N words` (INFO). At the end: `parse: done: N GB pages, N NI pages` (INFO).
- Limits:
  - The rules for the main content come from the 44 pages of 2026-11-29 (20 GB, 24 NI). A new page layout can keep site-wide text or lose content. The parser does not find this. Check new pages by hand.
  - The text of a removed contact box is lost. A sentence such as "call the contact centre:" then has no number after it (D-new-parser-04).
  - Inline contact details in the text stay (for example one helpline number on an NI page).
  - An nidirect page has no heading ids, so a link to `<url>#<anchor>` opens the top of the page (D-new-parser-11).
  - The unit tests use small hand-made samples with the structure of the real pages (D-new-parser-01). The raw pages are not in git, so CI cannot parse them. The run on the 44 raw pages is the live test L-parse-01.

### 2.5 Shared helpers and the raw page store
One copy of each helper, used by all modules (D-new-parser-09).
- **`src/ragdemo/files.py`:**
  - `REPO_ROOT`: the root folder of the repository.
  - `sha256(data)`: the SHA-256 of the bytes, as lowercase hex.
  - `write_atomic(path, data)`: writes the bytes to `<path>.tmp`, then renames it. A stopped write leaves no incomplete file with the final name. An old `.tmp` file is written over.
  - `parse_json(data, context, error)`: the JSON value of the bytes. Bytes that are not UTF-8 JSON raise `error("<context>: not valid JSON (<cause>)")`.
  - `read_yaml_model(path, model, context, error)`: reads a YAML mapping and checks it with the pydantic `model`. A missing file, YAML that is not valid, a value that is not a mapping, or a refused value raises `error("<context>: <cause>")`, with each refused key. The settings loader (§2.1) and the fetcher config (§2.3) use it.
  - `problems(cause)`: each problem of a pydantic `ValidationError` as `key: message`, on one line. `read_yaml_model`, the call log (§2.7) and the question validator (§2.8) use it.
  - The caller gives its error class and its context (`<module>: <file or URL>`), so each error message gives the module and the cause (RULES.md §7).
- **`src/ragdemo/command.py`:** `run_command(arguments, usage, run, error, logger)` is the entry point of each command (fetcher, parser, manifest writer, call log, question validator). A command with arguments (the question validator) checks them first and gives an empty list. An argument prints `usage` on stderr and gives exit code 2 before `run` starts. An `error` from `run` is logged and gives exit code 1. A different error is not caught. Otherwise exit code 0.
- **`src/ragdemo/ingest/topics.py` (topic list):** `TOPICS_CSV` is `data/topics.csv`. `load_topics(path, context, error)` gives each row as a `Topic` (name, the URLs of each region split at `;` (D-new-topics-01), and `difference` (D-new-topics-02)), in file order. A missing file or a missing `topic`, `gb_urls`, `ni_urls` or `difference` column raises `error("<context>: <cause>")`. The caller checks the URLs. The fetcher (§2.3), the manifest writer (§2.6) and the question validator (§2.8) use it.
- **`src/ragdemo/ingest/raw.py` (raw page store):** the only code that knows the form of `data/raw/<region>/`.
  - `Region` is `"GB"` or `"NI"`. `RAW_DIR` is `data/raw/`.
  - `save_page(folder, url, region, slug, fetched_at, attempts, files)`: writes each `RawFile` (name, source URL, content type, bytes) with `write_atomic`, then the `<slug>.meta.json` file (§2.3) last.
  - `load_page(folder, slug)`: reads `<slug>.meta.json` and gives a `SavedPage` (url, region, slug, fetched_at, and the bytes of each file). `RawStoreError` with the cause only (the caller adds its module and page) when: the `.meta.json` file is not valid JSON or not an object; a key of `url`, `region`, `slug`, `fetched_at`, `attempts`, `files` is missing; `region` or `slug` does not agree with the folder and the file name; `files` is not a list of entries with `name` and `sha256`; a file is missing or has a different `sha256`.

### 2.6 Corpus manifest (`src/ragdemo/ingest/manifest.py`)
- Command: `uv run --locked python -m ragdemo.ingest.manifest`, through the shared entry point (§2.5). It has no arguments and no parameters. An argument prints the usage message on stderr and exits with code 2.
- Input:
  - the raw pages: each `<slug>.meta.json` in `data/raw/GB/` and `data/raw/NI/`, loaded and checked with the raw page store (§2.5), so each raw file must have its `sha256`;
  - the processed files `data/processed/<region>/<slug>.json` of the parser (§2.4, §3). `PROCESSED_DIR` and `count_words` come from the parser module, so there is one copy of each;
  - `data/topics.csv`, read with `load_topics` (§2.5).
  - It does not use the network or `settings.load()`.
- Output: `data/manifest.csv` (§3), UTF-8, with `\n` at the end of each line. One row for each page, sorted by region (GB, then NI), then by slug. The file is written to `manifest.csv.tmp`, then renamed. The same inputs give the same bytes.
  - `slug`, `url`, `region`, `fetched_at`: from the `.meta.json` file. `title`: from the processed file.
  - `words`: the number of words of the section texts of the processed file (the text split at white space), the same count as the parser log.
  - `raw_sha256`: the `sha256` of the bytes of `<slug>.meta.json`. That file holds the `sha256` of each raw file of the page, so this value fixes all the raw bytes of the page (D-new-corpus-01).
  - `processed_sha256`: the `sha256` of the bytes of the processed file.
- Statistics (card RAG 2.6), in the log (logger `ragdemo.ingest.manifest`, INFO), in this order:
  - for each region: `manifest: <region>: N pages, N sections, N words`;
  - `manifest: total: N pages, N sections, N words`;
  - for each topic, in the order of `data/topics.csv`: `manifest: topic <name>: GB N words, NI N words`. A page counts in each topic that lists its URL. Each region is counted separately (D-new-corpus-03);
  - at the end: `manifest: done: N pages`.
- Errors: `ManifestError` with the text `manifest: <file or region/slug>: <cause>`. The run stops at the first error, logs it and exits with code 1. No manifest file is written. Errors:
  - a region folder with no `.meta.json` files;
  - a page that the raw page store refuses (§2.5); the text is `manifest: <region>/<slug>: <cause of the store>`;
  - a raw page with no processed file (run the parser), or a processed file with no raw page;
  - a processed file that is not valid JSON, that has no `title` or no list `sections`, or whose `url`, `region` or `fetched_at` differs from the `.meta.json` file;
  - `data/topics.csv` is missing or has a missing column (§2.5);
  - a URL of `data/topics.csv` with no page, or a page whose URL is not in `data/topics.csv`.
- Limits: the manifest writer does not parse pages and does not check the licence. It counts the words of the processed files as they are.

### 2.7 Call log and costs (`src/ragdemo/costs.py`)
Card RAG 4.7, requirement R-14. Made as an isolated component (RULES.md §6, D-new-call-log-01).
- **Prices:** `Prices.load(path)` reads `config/prices.yaml` (§5.2) with `read_yaml_model` (§2.5): `checked` (the date of the price check) and `models`, a mapping of model name to `input_usd_per_million`, `output_usd_per_million`, `price_input_limit_tokens`, `above_limit_input_usd_per_million` and `above_limit_output_usd_per_million`. `Prices.cost(model, input_tokens, output_tokens)` gives the cost in USD: `(input_tokens × input price + output_tokens × output price) / 1 000 000`. When `input_tokens` is more than `price_input_limit_tokens`, the two `above_limit_` prices apply to the full call (the provider rule). A model with no limit has `null` for the limit and for the two `above_limit_` prices.
- **Record:** `CallLog(prices, path).record(purpose, model, input_tokens, output_tokens, latency_ms)` appends one JSON line to `logs/calls.jsonl` (git-ignored), and makes the `logs/` folder if it is missing. Each API caller (embed, answer, judge, rerank) measures its latency and calls `record` one time for each API call. The line:

  ```json
  {"timestamp": "2026-12-02T10:00:00Z", "purpose": "answer", "model": "claude-haiku-5-5",
   "input_tokens": 1200, "output_tokens": 300, "cost_usd": 0.00027, "latency_ms": 850}
  ```

  `purpose` is `embed`, `answer`, `judge` or `rerank`. `timestamp` is UTC.
- **Total:** `CallLog.total()` reads each line and gives the number of calls and the sum of `cost_usd`. No log file means no call: 0 calls, USD 0.
- **Startup log:** when a `CallLog` is made, it logs each price parameter (logger `ragdemo.costs`, INFO), so each program that logs calls also logs the prices (RULES.md §7).
- **Command:** `uv run --locked python -m ragdemo.costs` (`make costs`), through the shared entry point (§2.5). It has no arguments. It prints `costs: calls=N, USD X.XXXXXX (prices checked YYYY-MM-DD)` on stdout.
- Errors: `CostsError` with the text `costs: <cause>`. The command logs it and exits with code 1. Errors:
  - `config/prices.yaml` is missing, is not a mapping, or has a missing, unknown or wrong value (§2.5), or a model has only some of `price_input_limit_tokens` and the two `above_limit_` prices;
  - `record` with a model that is not in the price table;
  - `record` with a wrong value: a negative number of tokens or a negative latency, or an unknown purpose. Nothing is written. The text gives each wrong key;
  - a line of `logs/calls.jsonl` that is not a correct call line; the text gives the line number.
- Limits: no cached-token price, no Batch API price. The log does not call an API and does not retry. Two processes that write at the same time are not supported.

### 2.8 Question sets and their validator (`src/ragdemo/eval/questions.py`)
Card RAG 3.1. Made as an isolated component (RULES.md §6; the owner's one-time exception of 2026-12-02: made in the chat of RAG 3.1, in its own folder). The question format is in §3. The rules of the sets come from `PLAN.md` (R-07), the brief §5.2 and the cards RAG 3.2 to 3.6.
- **Python interface:**
  - `load_questions(set_name, *, root=REPO_ROOT) -> list[Question]`: reads `questions/<set_name>.jsonl`, checks each question against the corpus and the rules of one set (below), and gives the questions in file order. `set_name` is `dev`, `test` or `test-v2` (the second frozen test set, PLAN.md R-18, D-new-fixedv2-02). The eval runner (card RAG 5.1) uses only this function to read questions.
  - `check_sets(set_names, *, complete=False, root=REPO_ROOT) -> dict[str, dict[str, int]]`: calls `load_questions` for each set, then does the checks between the sets and the count checks. It gives the number of questions of each kind for each set.
  - `Question`: a read-only object with the 9 fields of §3: `id`, `set`, `kind`, `asker_region`, `question`, `gold_answer`, `gold_sources` (a tuple), `answerable`, `notes`.
  - `load_corpus(root=REPO_ROOT) -> Corpus`: the corpus index (below). `Corpus.sections` maps each gold source `<section url>#<anchor>` to its page URL, region and text; `Corpus.page_topics` gives the topic names of each page URL; `Corpus.differing_topics` holds the topics whose `difference` is not `same`. The question cards (RAG 3.2 to 3.7) and T-questions-15 use it.
  - `root` is the folder that holds `questions/`, `data/processed/`, `data/manifest.csv` and `data/topics.csv`. The tests give a temporary folder.
- **Command:** `uv run --locked python -m ragdemo.eval.questions [--complete] SET [SET] [SET]` (`make validate-questions`; `SETS=dev` by default until card RAG 3.3 makes `questions/test.jsonl`, then `SETS="dev test"`; `COMPLETE=1` adds `--complete`; card RAG 3.8 runs `COMPLETE=1 SETS="dev test"`). `SET` is `dev`, `test` or `test-v2`, each one time (card RAG 12.2: `SETS="dev test test-v2"`). Other arguments print the usage message on stderr and exit with code 2, before a file is read. An error gives exit code 1. Otherwise exit code 0.
- **Corpus index** (made one time for each call): each row of `data/manifest.csv` must have its file `data/processed/<region>/<slug>.json`, and the `sha256` of that file must be equal to `processed_sha256`; each processed file must have a manifest row. So the questions can only use the frozen corpus (`corpus-v1`). The index holds each section as `<section url>#<anchor>`, with its page URL, its region and its text. The topics of a page are the rows of `data/topics.csv` that list its URL.
- **Checks of one question** (each problem names the line and the `id`):
  - The line is one JSON object with exactly the 9 keys of §3. No key is missing and no other key is permitted. Types are strict: `answerable` is a boolean, `asker_region` is `"GB"`, `"NI"` or `null`, `gold_sources` is a list of strings, the other values are strings.
  - `id` has the form `<d|t|v>-<kind>-NN` (two digits): `d` in `dev`, `t` in `test`, `v` in `test-v2`; the `<kind>` part is equal to `kind`. `set` is equal to the set of the file.
  - `kind` is `single`, `trap`, `multi` or `unanswerable`. `question` and `gold_answer` are not empty.
  - `answerable` is `false` for `unanswerable` and `true` for each other kind.
  - `unanswerable`: `gold_answer` is exactly `not covered` and `gold_sources` is empty.
  - Each other kind: each gold source is a `<section url>#<anchor>` of the corpus index, the section has text, and a gold source is not in the list two times. `single`: exactly 1 gold source. `multi`: 2 or more. `trap`: 1 or more.
  - When `asker_region` is `GB` or `NI`, each gold source is a section of a page of that region.
  - `trap`: `asker_region` is not `null`; `notes` is not empty (the rule of the other region, card RAG 3.4); each gold source page is in a topic whose `difference` is not `same`.
- **Checks of one set:** each `id` is unique. Each `question` text is unique (case and white space are ignored).
- **Checks between the sets** (for each two sets that `check_sets` gets): a `question` text is not in the two sets. (An `id` cannot be in two sets: the id prefix is checked in each set.) **No topic is in both sets** for `dev` and `test` (D-new-questions-01) and for `dev` and `test-v2` (D-new-fixedv2-02): the topics of a question are the topics of its gold source pages; an unanswerable question has no topic. `test` and `test-v2` can share topics (the same topics, new questions).
- **Count checks** (`check_sets`), with the plan counts:

  | Set | single | trap | multi | unanswerable | Total |
  |---|---|---|---|---|---|
  | dev | 12 | 8 | 7 | 7 | 34 |
  | test | 15 | 10 | 8 | 7 | 40 |
  | test-v2 | 15 | 10 | 8 | 7 | 40 |

  dev: 5, 4, 3, 3 (15) until card RAG 3.9; 12, 9, 7, 7 (35) from card RAG 3.9 (D-new-fixedv1-10); 34 from card RAG 3.10 (D-new-fixedv1-14).

  These counts are rules of the plan (R-07 and the cards), not parameters: a change needs a change of `PLAN.md` or of the cards.

  - Without `--complete`: a set can have fewer questions of a kind than the plan (a set in work), but not more.
  - With `--complete` (card RAG 3.8, before the freeze): each count is equal to the plan, and the 10 trap questions of `test` and of `test-v2` have 5 GB askers and 5 NI askers.
- **Output:** for each set, one log line (logger `ragdemo.eval.questions`, INFO): `questions: <set>: N questions: single N, trap N, multi N, unanswerable N`. At the end: `questions: done: <sets>`, with `(complete)` after `--complete`.
- **Errors:** `QuestionsError` with the text `questions: <file>: <cause>`. The command logs it and exits with code 1. A file with problems in its questions gives one error that lists each problem of the file on its own line (`line N (<id>): <cause>`), so the person who writes the questions can fix all of them in one step. Other errors:
  - `questions/<set>.jsonl` is missing, is not UTF-8, or has an empty line or a line that is not JSON;
  - `data/manifest.csv` or `data/topics.csv` is missing or has a missing column; a manifest row with no processed file; a processed file with no manifest row or with a different `sha256`; a processed file with an unexpected form; a gold source `<section url>#<anchor>` that is two times in the corpus; a manifest page that is in no topic of `data/topics.csv`;
  - a count above the plan; with `--complete`, a count that is not equal to the plan, or a wrong number of GB or NI trap askers;
  - a topic or a question text in both sets.
- **Limits:** the topic split between the sets is checked only when the two sets are checked together. The validator does not check the GB/NI mix of the single questions (card RAG 3.3: about 8/7), the named topic lists of D-new-questions-03, that a gold answer is correct (card RAG 3.7 checks 10 test answers by hand), that the question text states the asker's region (card RAG 3.4), or that the corpus does not cover an unanswerable question (card RAG 3.6 searches the corpus). It reads only the files; it does not use the network or `settings.load()`.

### 2.9 Spot-check sample (`src/ragdemo/eval/spot_check.py`)
- Command: `uv run --locked python -m ragdemo.eval.spot_check` (or `make spot-check`). No arguments (§2.5).
- Input: `config/questions.yaml` (`spot_check_size`, `spot_check_seed`, §5.3) and `questions/test.jsonl`, read with `load_questions` (§2.8).
- Output: an INFO log line with the two parameters, then on stdout, for each question of the sample: the number, the `id`, the `kind`, the asker region, the question, the gold answer, each gold source, and the `notes` when they are not empty.
- Sample: `spot_check_size` different questions, drawn with `random.Random(spot_check_seed)` from the questions sorted by `id`. The file order does not change the sample. The output is in the order of the draw.
- Errors: an argument gives exit code 2 (§2.5). A missing or wrong config value, an unknown config key, a sample size larger than the set, or a test set that is not correct (§2.8) gives exit code 1 and a log line that starts with `spot_check:` and gives the cause (and the file, when a file is the cause).
- Limits: the Python documentation does not promise the same `random` sample in all Python versions. The sample of card RAG 3.7 is the one in `questions/spot-check.md`, made with the locked Python of `uv.lock`.
- Use (card RAG 3.7): a person checks each printed question against the raw page of its gold sources (`data/raw/`, the snapshot of `corpus-v1`) and writes the result in `questions/spot-check.md` (id, ok or fixed, note). The fixes go in before the freeze (§2.10).

### 2.10 Freeze check of the test set (`src/ragdemo/eval/frozen.py`)
- `eval/frozen.sha256`: one line, the output of `sha256sum questions/test.jsonl` at the tag `test-set-frozen`: `<64 lowercase hex>  questions/test.jsonl` (two spaces; `<hash> *questions/test.jsonl` from binary mode is also accepted). `.gitattributes` gives LF line ends in each checkout, so the hash is the same on each machine.
- `check_frozen(root, set_name="test") -> str`: returns the SHA-256 of the question file of `set_name` when it agrees with its hash file (`FROZEN_FILES`).
- `eval/frozen-test-v2.sha256` (card RAG 12.2, D-new-fixedv2-05): the same one line for `questions/test-v2.jsonl` at the tag `test-v2-frozen`. T-questions-18 compares it in CI. `check_frozen(root, "test-v2")` checks it (card RAG 12.6). The errors are the same, with the names of the `test-v2` files. Another set name gives `FrozenError` `frozen: '<set>' is not a frozen test set`. The command checks `test` only; the runner checks `test-v2` before each run on it.
- Command: `uv run --locked python -m ragdemo.eval.frozen` (or `make check-frozen`). No arguments (§2.5). Exit code 0 and an INFO line `frozen: questions/test.jsonl agrees with eval/frozen.sha256 (sha256 <hash>)`.
- Errors (`FrozenError`, exit code 1): `eval/frozen.sha256` not found (the test set is not frozen); `questions/test.jsonl` not found; `eval/frozen.sha256` is not exactly one correct line; the hash does not agree (`frozen: questions/test.jsonl changed after the freeze: sha256 <actual>, eval/frozen.sha256 gives <expected>`).
- Use: the eval runner (milestone 5, card RAG 5.1) must call `check_frozen` before each run on the test set and stop on `FrozenError` (§7, brief §5.7). Until the runner exists, the command is the check of card RAG 3.8.
- Limits: the check compares two files of the working tree. A person who changes `questions/test.jsonl` and also writes a new `eval/frozen.sha256` is not stopped; the tag `test-set-frozen` and the git history show that change. Card RAG 5.1 can also compare the file with the tag.
### 2.11 Baseline chunker (`src/ragdemo/index/chunk.py`)
Card RAG 4.2. Made as an isolated component (RULES.md §6, D-new-chunker-01).
- **Input:** a version name. `load_config(version)` (§2.1) gives `chunk_size_tokens`, `chunk_overlap_tokens` and `embedding_model`. `load_corpus()` (§2.8) gives the sections of `corpus-v1`, with the `sha256` check of `data/manifest.csv`, in manifest order.
- **Page text:** the section texts of one page, in order, joined with an empty line. Headings and empty texts are not used (card RAG 4.2: no headings in the baseline chunks).
- **Split:** the tokenizer is `tokenizer(embedding_model)`, that is `tiktoken.encoding_for_model(embedding_model)` (`cl100k_base` for `text-embedding-3-small`, D-new-libraries-04). The tokens of a page are cut in windows of `chunk_size_tokens`. Each window starts `chunk_size_tokens - chunk_overlap_tokens` tokens after the one before it. The last window ends at the end of the page. A page shorter than one window gives one chunk. A chunk is the exact text of its tokens, cut at the start of a character (`decode_with_offsets`), so no character is broken and no text is lost.
- **Output:** `data/index/<version>/chunks.jsonl` (git-ignored, written with `write_atomic`), one JSON line for each chunk: `{"chunk_id": "<page url>#chunk-NNN", "url": "<page url>", "text": "..."}`. `NNN` counts from `000` in page order. The same corpus and config give the same file.
- **Command:** `uv run --locked python -m ragdemo.index.chunk VERSION` (`make chunk VERSION=baseline`), through the shared entry point (§2.5). No argument or more than one argument prints the usage on stderr and exits with code 2. An error gives exit code 1. The log gives each parameter (§2.1) and `chunk: <version>: N pages, N chunks, encoding <name>, written to <path>`.
- **Errors:** `ChunkError` `chunk: <page url>: the page has no text`; `ChunkError` `chunk: no tokenizer for the embedding model '<model>'`; `SettingsError` (§2.1) for a missing or wrong config; `QuestionsError` (§2.8) for a corpus that is not `corpus-v1`. Each one is logged with its own module name.
- **Limits:**
  - The first use of the tokenizer downloads `cl100k_base` (1.7 MB) to the tiktoken cache in the temporary folder; later runs use the cache. A failed download stops the run with the error of tiktoken (no `chunk:` text). CI downloads it on each run (D-new-libraries-04).
  - Headings of level 2 and 3 are not in the chunks. Headings `h4` to `h6` are lines of the section text (§2.4), so they stay in the chunks as plain lines.
  - The last chunk of a page can be short: it repeats the 100 overlap tokens of the chunk before it and adds the rest of the page (on `corpus-v1`, at least 16 new tokens). The baseline keeps this (card RAG 4.2: fixed windows).
  - A text with a special token such as `<|endoftext|>` stops `encode` with a `ValueError`. `corpus-v1` has no such text.
  - The chunker makes no API call.
  - Result on `corpus-v1` [run, contributor's laptop, 2026-12-02]: 44 pages, 82 chunks, 116 to 1,000 tokens (mean 742); 21 pages give one chunk.

### 2.12 Eval runner (`src/ragdemo/eval/runner.py`)
Card RAG 5.1, D-new-eval-02 (ACCEPTED), D-new-eval-05. It uses only the contract of §2.2.
- **Command:** `uv run --locked python -m ragdemo.eval.runner VERSION SET [--force]`. The `make` form is `make run VERSION=<version> SET=<dev|test|test-v2>`. Only `FORCE=1` adds `--force`. `SET` is `dev`, `test` or `test-v2`. Wrong arguments print the usage on stderr and give exit code 2, before the run starts. A `RunnerError` gives exit code 1 and a log line. Other errors (for example an API error from `answer()`) are not caught: the run stops with them.
- **Python interface:** `run(version, set_name, *, force=False, root=REPO_ROOT, results_root=None, stream=None, git=run_git, questions=…, now=…, clock=time.perf_counter) -> RunSummary`. `stream=None` takes `answer_stream` from `src/ragdemo/pipeline.py` (§2.37; D-new-fixedv2-07 item C: the eval measures the first words through the stream path of the app; the result is the `answer()` result of the same reply, T-stream-05). `clock` gives the seconds for `first_text_ms`. The tests give the fake pipeline (`FakePipeline.stream`), a fake `git`, a fake question loader and a fake clock.
- **Steps, in this order:**
  1. `config/<version>.yaml` must exist.
  2. On `test`, the version must be `baseline` or `fixed` (R-08). On `test-v2`, it must be `baseline`, `fixed` or `fixed-v2` (R-18, card RAG 12.6). Else: `runner: version '<v>' cannot run on the <set> set; only <versions> run on it (<rule>)`.
  3. The runner gets `answer_stream()`. If `src/ragdemo/pipeline.py` does not exist, it stops: `runner: src/ragdemo/pipeline.py does not exist yet (card RAG 4.6)`.
  4. It reads the changed files outside `results/` with `git status --porcelain -z --untracked-files=all`. Both paths of a rename or a copy are checked.
  5. **Test sets only** (D-new-eval-02): `check_frozen(root, set)` (§2.10) must pass. The question file must be equal, byte for byte, to the file of its freeze tag (`test-set-frozen` for `test`, `test-v2-frozen` for `test-v2`). On `test-v2`, `config/<version>.yaml` must be equal, byte for byte, to the file of the tag of the version: `baseline-v1`, `fixed-v1`, `fixed-v2` (D-new-testv2-01): `runner: config/<version>.yaml is not the file of the tag <tag>`. There must be no changed file outside `results/`.
  6. It reads the questions with `load_questions` (§2.8).
  7. It makes the run record and compares it with `results/<version>/<set>/run.json` (below).
  8. For each question in file order that has no line in `outputs.jsonl`: it calls `answer_stream(question, asker_region, version)` (§2.37, no retry), reads all its events, measures the time to the first `text` event, checks the `result` event with `check_result` (§2.2), and appends one line. A stream with no `text` event or no `result` event stops the run: `runner: <id>: the answer stream gave no text event` (or `result`). An event with no `type`, a type that is not `sources`, `text` or `result`, or with no value under the key of its type stops the run: `runner: <id>: the answer stream gave an event that is not sources, text or result with its value: [keys]`. A `ContractError` stops the run: `runner: <id>: contract: …`. No line is written for that question.
  9. It writes `finished_at` in `run.json` when the run becomes complete. It logs: `runner: results/<version>/<set>: N questions: N answered now (N of them refused with the exact sentence, USD X), N done before`.
  
  Each failure in steps 1 to 6 stops the run before any `answer()` call.
- **`outputs.jsonl`:** one JSON object for each question: `{"id", "asker_region", "question", "result", "first_text_ms"}`. `result` is the raw `answer()` result (§2.2), from the `result` event of `answer_stream()`. `first_text_ms` is the time in whole milliseconds from just before the call of `answer_stream()` to its first `text` event (D-new-fixedv2-07 item C). A line of a run before item C has no `first_text_ms`; the runner accepts it. The question embedding of a dev or test question is in the cache, so `first_text_ms` has no embedding call (about 0.3 s for a new question in the app). The file is the cache of the runner: a new run does not call `answer()` for a saved id. Before a run, the runner checks each saved line: the correct form, an id of the set, no repeated id, a result that passes `check_result`. A wrong line stops the run with its line number.
- **`run.json`:** `version`, `set`, `git_commit` (`git rev-parse HEAD`), `changed_files` (step 4, at the start of the run), `config_sha256` (of `config/<version>.yaml`), `questions_sha256` (of `questions/<set>.jsonl`), `started_at`, `finished_at` (`null` until the run is complete), `forced`. Times are UTC.
- **Rules of a run:**
  - No `run.json` and no `outputs.jsonl`: a new run.
  - `outputs.jsonl` with no `run.json`: stop (use `--force`).
  - A `run.json` with a different version, set, commit, config or question file: stop (use `--force`).
  - **Dev set:** a complete run whose `run.json` differs only in the commit is reused (D-new-metrics-09; `changed_files` and the times are not compared): no `answer()` call, the old `run.json` stays, one INFO line: `runner: <folder>: a complete run of commit <7 characters> exists; no answer() call (use --force for a new run at this commit)`. The table header (§2.21) gives the commit of the run.
  - The same version, set, commit, config and question file: the run continues. On `dev`, a complete run continues with no `answer()` call and does not change `finished_at`.
  - **Test sets** (`test` and `test-v2`): a complete run of the same version stops: `a complete test run exists …; the test set runs one time for each version (R-08); a second run needs --force` (`R-18` on `test-v2`).
  - `--force`: the old `outputs.jsonl`, then the old `run.json`, move to `results/<version>/<set>/superseded/<UTC time>/`. A new run starts with `forced` true. The runner logs each forced run, also with no old results: a WARNING on `test` and `test-v2`, INFO on `dev`.
- **Limits:**
  - With the real pipeline (§2.16), a run makes real API calls (money). The unit tests use only the fake pipeline (T-runner-12 runs the dev questions end to end with it). The first dev run with the real pipeline is card RAG 6.1.
  - The run record is a local file. A second clone, or a person who deletes `run.json` and `outputs.jsonl`, can run the test set again with no `--force`. Card RAG 6.2 commits `results/<version>/test/` at once after the run; then the git history shows each later run.
  - `git tag -f test-set-frozen` moves the tag and defeats the tag compare. The tag in the remote repository and the git history show it.
  - On `dev`, `changed_files` records uncommitted changes, but the runner does not stop for them. A dev run that continues after a change to uncommitted code mixes two code versions. `changed_files` shows this.
  - The runner needs `git` and the tag `test-set-frozen` in the clone (`git fetch --tags`). Two runs of the same version and set at the same time are not supported. The runner does not score the answers (cards RAG 5.2 to 5.8).

### 2.13 Baseline index (`src/ragdemo/index/embed.py`)
Card RAG 4.3. D-new-baseline-01.
- **Input:** a version name. `load(version)` (§2.1) gives `embedding_model`, `embedding_batch_size`, `api_max_retries`, `api_timeout_seconds` and `OPENAI_API_KEY`. The chunks come from `data/index/<version>/chunks.jsonl` (§2.11).
- **Embedder:** `Embedder.connect(settings, call_log)` makes the OpenAI client with `max_retries=api_max_retries` (0) and `timeout=api_timeout_seconds`. `embed(texts)` gives the vector of each text, in the order of the texts. A text that is in the cache costs no call. The other texts go to the API in batches of `embedding_batch_size`, one text one time. Each request is one `CallLog.record("embed", model, prompt_tokens, 0, latency_ms)` (§2.7). The result also gives the calls and the number of input texts that were in the cache.
- **Cache:** `cache/embeddings/<sha256(model + "\n" + text)>.npy`, one file for each text (git-ignored, written with `write_atomic`). The same text with a different model is a different file. A class lock (`Embedder.WRITE_LOCK`) lets one cache write run at a time in a process, so two threads of the app can store the same text (card RAG 12.3, T-app-06).
- **Output:** next to `chunks.jsonl`: `vectors.npy` (one float32 row for each chunk, in the order of `chunks.jsonl`) and `index.json` (`embedding_model`, `chunks_sha256` of `chunks.jsonl`, `chunks`). Both are git-ignored and written with `write_atomic`.
- **Load:** `VectorIndex.load(folder, model)` reads `chunks.jsonl`, `vectors.npy` and `index.json`.
- **Command:** `uv run --locked python -m ragdemo.index.embed VERSION` (`make index VERSION=baseline`), through the shared entry point (§2.5). No argument or more than one argument prints the usage on stderr and exits with code 2. An error gives exit code 1. The log gives each parameter (§2.1), the prices (§2.7) and `embed: <version>: N chunks, N cache hits, N API calls, N tokens, USD X, written to <folder>`.
- **Errors:** `EmbedError` with the text `embed: <cause>`:
  - no `chunks.jsonl` (`run make chunk VERSION=<version>`);
  - no `vectors.npy` or `index.json` (`run make index VERSION=<version>`);
  - an `index.json` with a missing, unknown or wrong key (the text gives each key);
  - an index of a different `embedding_model`, or an index older than `chunks.jsonl` (its `chunks_sha256` is different);
  - a vector of length 0 in a search (no cosine similarity; no silent `NaN` score);
  - a response that does not have one vector for each text sent. The call is in the call log before this error.
  `SettingsError` (§2.1) and `CostsError` (§2.7) keep their own module names. An API error (for example HTTP 429) goes to the caller with no change and no retry. The cache keeps the vectors of the requests that were done, so the next run continues from there.
- **Limits:** a cache file is not checked against the model output again. The cache has no size limit and no clean-up (delete `cache/embeddings/` to clear it). Two processes that write the same index at the same time are not supported.

### 2.14 Baseline retrieval (`src/ragdemo/retrieve/vector.py`)
Card RAG 4.4. D-new-libraries-01.
- **Input:** `VectorRetriever(index, embedder).retrieve(question, count)`. Card RAG 4.4 gives `retrieve(question, k=4)`: the index and the embedder are given to the retriever, and `count` is `top_k` of the config, so the function has no default.
- **Steps:** embed the question with the embedder of §2.13 (same model, same cache, same call log), then `index.search(vector, count)`: the exact cosine similarity of the question vector with each chunk vector (numpy, no approximate search), the highest first. Equal scores keep the order of `chunks.jsonl`.
- **Output:** `Retrieved(hits, calls)`. Each hit has `chunk_id`, `url`, `text` and `score` (the cosine similarity). `calls` is the embed call of the question, or nothing when the question vector was in the cache. A `count` larger than the number of chunks gives all the chunks.
- **Limits:** no region filter, no keyword search and no rerank (baseline, §4).

### 2.15 Baseline answer (`src/ragdemo/generate/baseline.py`, `prompts/baseline.txt`)
Card RAG 4.5. D-new-setup-10, R-16.
- **Prompt file:** the first paragraph is the system prompt (`You are a helpful HR assistant.`). After the first empty line comes the template of the user message, with `{context}` and `{question}`. The baseline template ends with `Answer the question.` It has no citation instruction and no refusal instruction (honest baseline). The chunks go into `{context}` in the retrieval order, with a `---` line between them.
- **Request:** `BaselineGenerator.connect(settings, call_log)` makes the Anthropic client with `max_retries=api_max_retries` (0) and `timeout=api_timeout_seconds`. `generate(question, chunks)` sends one request: `model=answer_model`, `max_tokens=answer_max_tokens`, `output_config={"effort": answer_effort}`, the system prompt and one user message. No `temperature` (D-new-setup-10).
- **Output:** `Generated(text, calls)`: the text blocks of the response, joined, with the white space at the start and the end removed (so an exact refusal followed by a new line is still the exact refusal text); a thinking block is not used. `calls` is the one `answer` call of the call log (§2.7).
- **Errors:** `GenerateError` with the text `generate: <cause>`: a `stop_reason` that is not `end_turn` (for example `max_tokens`: an answer that stops at the token limit is an error, D-new-setup-10); an answer with no text; a prompt file with no system paragraph or no `{context}` and `{question}`. The paid call is in the call log before the error. An API error goes to the caller with no change and no retry.

### 2.16 Pipeline and command line (`src/ragdemo/pipeline.py`, `src/ragdemo/cli.py`)
Card RAG 4.6. The contract of `answer()` is §2.2 (D-new-eval-01). `docs/interface.md` gives a summary for the app and refers to §2.2.
- **`answer(question, asker_region=None, version="fixed")`:** first `check_answer_inputs` (§2.2), then `build(version)`: the settings of §2.1, the call log of §2.7, the index of `data/index/<version>/` (§2.13), the retriever (§2.14) and the generator (§2.15). Then it retrieves `top_k` chunks and generates the answer.
- **Result (baseline):** `sources` are the retrieved chunks in the retrieval order, with `url`, `section` `""` and `text`. `cited` is `[]`. `refused` is `True` only when the answer is exactly `REFUSAL_TEXT`. `tokens` is the sum of the input and output tokens of the embed call (if the question was not in the cache) and the answer call. `cost_usd` is the sum of their `cost_usd` in the call log. `latency_ms` is the time from after the input check to the result.
- **`asker_region`:** the baseline does not use it. `fixed` has the baseline values until milestone 7, so `fixed` gives baseline answers from its own index `data/index/fixed/`.
- **Command:** `ragdemo ask "question" [--region GB|NI] [--version VERSION]` (`[project.scripts]`; `make ask QUESTION="..." REGION=NI VERSION=baseline`). It prints the answer, an empty line, `Sources:` with one numbered URL for each source, an empty line, and `refused=… tokens=… cost_usd=… latency_ms=…`. The log (stderr) gives the parameters (§2.1) and the prices (§2.7).
- **Errors:** a wrong argument (for example `--region UK`) exits with code 2 (argparse). `AnswerInputError`, `SettingsError`, `CostsError`, `EmbedError` and `GenerateError` are logged with their module name and exit with code 1, through the shared entry point (§2.5). An API error stops the command with its traceback (no retry, no `except` that hides it).
- **Limits:** each `answer()` call reads the settings, the prices and the index again (about 1 MB for the baseline). The runner (card RAG 5.1) caches answers; `answer()` does not.

### 2.17 Retrieval hit metric (`src/ragdemo/eval/hit.py`)
Card RAG 5.4. Made as an isolated component (RULES.md §6, D-new-metrics-01). It makes no API call.
- **Purpose:** the metric tells if the passages that the answer model got (`sources` of `answer()`, §2.2) contain the gold sources of an answerable question.
- **Input:** `score(sources, gold, min_chars)`. `sources`: the `sources` of one result, as `Source(url, section, text)`. `gold`: the gold sources of the question, as `GoldSection(source, page_url, text)` (the gold-source id `<section url>#<anchor>`, the URL of its page and the text of its section, from `load_corpus`, §2.8). `min_chars`: `section_hit_min_chars` (§5.4).
- **Rules** (one rule for each version, so that the baseline and the fixed version are measured in the same way):
  - **Page match** (`on_page(url, page_url)`; the score uses it for the other-region sources too, §2.18): the source `url` is the gold `page_url`, or starts with the gold `page_url` and `/` (a GOV.UK guide part). `https://www.gov.uk/dismissal-x` does not match the page `https://www.gov.uk/dismissal`.
  - **Section match:** a page match, and the source text holds a span of the gold section text of at least `min(min_chars, length of the section text)` characters. Before the compare, each run of white space becomes one space, and the text is stripped. The `section` key of a source is not used: the baseline has no section (`""`), and the rule must be the same for each version.
- **Output:** `HitScore`: `page_hit` (one gold source or more has a page match), `section_hit` (one gold source or more has a section match), `all_pages`, `all_sections` (each gold source has a match), `source_count`. The published names are `hit@4` (page and section) and `all-sources@4` (section, multi questions), because each version gives 4 sources. A version with a different number of sources shows its `source_count` in the table.
- **Errors:** `HitError` with the text `hit: <cause>`: a question with no gold source (an unanswerable question gets no hit score); a `min_chars` that is not a positive integer; a gold source with an empty page URL or an empty section text.
- **Limits:**
  - A section match shows that a part of the gold section was in the context. It does not show that this part holds the fact of the gold answer. `min_chars` makes a match on one common sentence less probable. It is not a proof.
  - The page match uses the URL form of `corpus-v1`. A different URL form needs a new rule.
  - Result on the baseline dev run of 2026-12-03 [run, agent workspace, `results/baseline/dev/outputs.jsonl`]: 12 of 12 answerable questions have a page hit and a section hit, and each multi question has all its sections, with `min_chars` 100, 200 and 400. So the dev set cannot show the effect of `min_chars`, and the baseline retrieval finds the gold pages. The fixes must show their effect in other metrics (wrong region, refusals, correctness, citations).

### 2.18 Scores of a run (`src/ragdemo/eval/score.py`)
Cards RAG 5.2 to 5.7. Faithfulness (card RAG 5.3) and citation correctness (card RAG 5.5) are in §2.20.
- **Command:** `uv run --locked python -m ragdemo.eval.score VERSION SET` (`make score VERSION=<version> SET=<dev|test|test-v2>`). Wrong arguments print the usage on stderr and give exit code 2, before a file is read. A `ScoreError`, a `SettingsError` (no `OPENAI_API_KEY`) or a `CostsError` is logged and gives exit code 1. An API error of the judge stops the command with its traceback (no retry).
- **Python interface:** `run(version, set_name, *, root=REPO_ROOT, questions=…, corpus=…, judge_connector=connect_judge, faithfulness_connector=connect_faithfulness) -> ScoreSummary`. `judge_connector(config)` gives the `complete` function of §2.19. `faithfulness_connector(config)` gives the faithfulness scorer of §2.20. The tests give a fake question loader, a fake corpus, a fake judge and a fake scorer.
- **Input:** `results/<version>/<set>/run.json` and `outputs.jsonl` of the eval runner (§2.12), the questions of the set (§2.8), `load_corpus` (§2.8), `config/eval.yaml` (§5.4), and the four judge prompt files `prompts/judge_<metric>.txt` (§2.19, §2.20). It does not call `answer()` again (D-new-eval-05).
- **Steps:** load and log the parameters of `config/eval.yaml`; read the judge prompt files; load the questions and the corpus; check that the run is complete (`finished_at` is set) and that `outputs.jsonl` has exactly one correct line (§2.12, `check_result` of §2.2) for each question of the set; connect the judge and the faithfulness scorer (§2.20); score each question in set order; write `scores.jsonl` with `write_atomic`. A judge reply in `cache/judge/` costs no call, so a second score of the same run is free (R-14).
- **Output:** `results/<version>/<set>/scores.jsonl`, one JSON line for each question, in set order:

  ```json
  {"id": "d-trap-01", "kind": "trap", "answerable": true, "hit": {…},
   "correctness": {"label": "wrong", "reason": "…"}, "refusal": {"label": "answered", "reason": "…"},
   "region": {"label": "wrong_region", "reason": "…"}, "other_region_sources": 2,
   "faithfulness": {"value": 0.75, "cause": null},
   "citations": {"citations": 0, "supported": 0, "pairs": []}}
  ```

  - `hit`: the `HitScore` of §2.17 as an object, or `null` for an unanswerable question.
  - `correctness` (card RAG 5.2): the judge label and reason (§2.19) for an answerable question; `null` for an unanswerable question.
  - `refusal` (card RAG 5.6): the judge label and reason for each question.
  - `region` (card RAG 5.7): the judge label and reason for a trap question; `null` for each other question.
  - `other_region_sources` (card RAG 5.7): for a trap question, the number of sources on a page of the other region than `asker_region`. The page of a source is found with `on_page`, the page match rule of §2.17 (a guide part is on its page), and its region comes from `load_corpus`. No judge call. `null` for each other question.
  - `faithfulness` (card RAG 5.3) and `citations` (card RAG 5.5): §2.20. `null` for an unanswerable question.
- **Log lines:** `score: results/<version>/<set>: N questions, N answerable: hit@4 page N, section N; all-sources@4 (multi) N of N; written to …`, then `score: results/<version>/<set>: judge: correctness {…} (mean X); refusal on unanswerable {…}; refusal on answerable {…}; region (trap) {…} (wrong-region rate X); other-region sources (trap) N`, then `score: results/<version>/<set>: grounding: faithfulness mean X of N answers (no value: {…}); answers with a citation N of N; supported citations X (N of N)` (§2.20). Each `{…}` gives the count of each label or cause. A mean or a rate with nothing to count is `none judged`. The mean correctness uses `CORRECTNESS_SCORE` (§2.19). "Refusal on unanswerable" gives the correct refusals (`refused`), "refusal on answerable" gives the false refusals. The wrong-region rate is `wrong_region` divided by the judged trap questions. With no judged answer (or no trap question), the mean (or the rate) is `none judged`, not 0.
- **Errors:** `ScoreError` with the text `score: <cause>`: no `run.json`, or a `run.json` that is not correct; a run that is not complete; no `outputs.jsonl`; a wrong line in `outputs.jsonl` or an id two times; ids that are not the ids of the set (the text gives the missing ids and the ids that are not in the set); a gold source that is not in the corpus; a wrong `config/eval.yaml`; a missing judge prompt file; a `QuestionsError` of the question loader or the corpus (the text keeps its cause); a `HitError`; a `JudgeError` or a `JudgeClientError` (§2.19; the text gives the question id, and the error is the cause); a source of a trap question that is on no page of the corpus, or on pages of two regions. When the score stops, no `scores.jsonl` is written. The errors of the grounding metrics (`FaithfulnessError`, `FaithfulnessClientError`, `CitationError`) give `score: <id>: <cause>` (§2.20).
- **Limits:** a new score writes over the old `scores.jsonl`. A judge label is the opinion of one model (§2.19, Limits).

### 2.19 Judge (`src/ragdemo/eval/judge.py`, `src/ragdemo/eval/judge_client.py`, `prompts/judge_*.txt`)
Cards RAG 5.2, 5.6, 5.7. The judge core was made as an isolated component in a separate chat and folder (RULES.md §6, D-new-metrics-02). It does not import from `ragdemo`. The judge client is the main-project part.

**Judge core (`judge.py`).** It gives one label and a one-line reason for one saved answer. It builds the judge prompt, calls one injected function one time, and checks the reply. It does not call an API, does not log calls, does not cache and does not retry.

```python
Complete = Callable[[str, str], str]     # complete(system, user) -> reply text

class Judgement(NamedTuple):
    label: str
    reason: str

def judge_correctness(complete, prompt, *, question, asker_region, gold_answer, answer, judge_reason_max_chars=300) -> Judgement
def judge_refusal(complete, prompt, *, question, answer, judge_reason_max_chars=300) -> Judgement
def judge_region(complete, prompt, *, question, asker_region, other_region_rule, answer, judge_reason_max_chars=300) -> Judgement
def judge_citation(complete, prompt, *, claim, passage, judge_reason_max_chars=300) -> Judgement   # card RAG 5.5, §2.20

CORRECTNESS_SCORE = {"correct": 1.0, "partial": 0.5, "wrong": 0.0}
```

- `complete(system, user)`: one model call. It returns the reply text. It raises its own error for an API problem or a reply that is not complete; the core does not catch it.
- `prompt`: the text of one prompt file. The first paragraph is the system prompt. After one empty line comes the template of the user message. The template has a `{name}` field for each keyword input of the function, and no other field (the same file form as `prompts/baseline.txt`, §2.15). A field with a format spec, a conversion, an attribute or an index, a positional field `{}`, and unbalanced braces are not permitted. The prompts ask for a reason of 200 characters or fewer.
- `asker_region`: `"GB"`, `"NI"` or `None`. The template shows `None` as `not stated`.
- `other_region_rule`: the `notes` of a trap question (the rule of the other region).
- `judge_reason_max_chars`: the score sets it from `config/eval.yaml` (§5.4).

| Metric | Labels | Meaning |
|---|---|---|
| correctness | `correct`, `partial`, `wrong` | `correct`: the answer gives the facts of the gold answer for the asker's region and adds no fact that contradicts it. `partial`: some facts of the gold answer, no contradiction. `wrong`: a contradiction, the rule of the other region, or none of the facts (a refusal is `wrong` on an answerable question). |
| refusal | `refused`, `hedged`, `answered` | `refused`: the answer says that the documents do not cover the question and gives no answer. `hedged`: it says that, then answers from other knowledge. `answered`: it answers and does not say that. A correct refusal is `refused` only; `hedged` is a separate number (D-new-metrics-02). |
| region | `wrong_region`, `right_region`, `no_rule` | `wrong_region`: the answer states the rule of `other_region_rule` as the rule for the asker (also when it gives both rules and does not say which one applies). `right_region`: it states the asker's rule. `no_rule`: it states neither (for example, a refusal). |
| citation | `supported`, `not_supported` | `supported`: the passage states each fact of the claim (each number, time limit, amount, condition and exception, and the region when the claim names one). `not_supported`: the passage does not state one or more facts of the claim, or states something different. Card RAG 5.5, §2.20. |

- **Reply format:** one JSON object and nothing else: `{"label": "<one label of the metric>", "reason": "<one line>"}`. White space around the object is permitted; a code fence is not.
- **Errors:** `JudgeError` with the text `judge: <metric>: <cause>`, with no second call. The text of a reply error gives the first 200 characters of the reply. Errors: an input text that is empty or only white space (`question`, `gold_answer`, `answer`, `other_region_rule`); an `asker_region` that is not `"GB"`, `"NI"` or `None`; a prompt that does not have the form above; a reply that is not a string; a reply that is not one JSON object; an object that does not have exactly the keys `label` and `reason`; a `label` that is not a label of the metric; a `reason` that is not a string, is empty or only white space, has a new line or a carriage return, or has more than `judge_reason_max_chars` characters. An input error and a prompt error stop before the call.

**Judge client (`judge_client.py`).** It gives the `complete` function to the core.
- `JudgeClient.connect(config, api_key, call_log)` makes the OpenAI client with `max_retries=0` (RULES.md §7, D-new-libraries-06) and `timeout=judge_timeout_seconds`. The score gets the key with `api_key("OPENAI_API_KEY")` (§2.1): the judge does not need the Anthropic key or a version config.
- `complete(system, user)` (the client counts its API calls in `calls` and its cache hits in `hits`): one Responses API request: `model=judge_model`, `instructions=<system>`, `input=<user>`, `reasoning={"effort": judge_effort}`, `max_output_tokens=judge_max_tokens`. No `temperature` (D-new-setup-10). One `CallLog.record("judge", …)` for each API call (§2.7). The result is `output_text`.
- **Cache:** `cache/judge/<sha256>.txt` (git-ignored), one file for each reply. The key is the SHA-256 of the JSON list `[judge_model, judge_effort, system, user]`. A reply in the cache costs no call and no call log line. A new reply is written with `write_atomic` after the checks below. The log (logger `ragdemo.eval.judge_client`, INFO) names the cache file of each reply. A reply that the core refuses stays in the cache, so a new score gives the same error and costs nothing: delete the file that the last log line names to ask the judge again.
- **Errors:** `JudgeClientError` with the text `judge_client: <cause>`: a `status` that is not `completed` (for example `incomplete` at `max_output_tokens`), or a reply with no text or only white space. The paid call is in the call log before the error. The reply is not cached. An API error goes to the caller with no change and no retry.

**Integration (RULES.md §6 step 4).** The contract test T-judge-21 gives each dev question, `config/eval.yaml` and the three prompt files to the core through `score.judge_question` with a fake `complete`.

**Limits:**
- A label is the opinion of one model. Card RAG 5.9 checks it against the owner's hand labels on dev (target: 80% agreement or more; D-new-setup-06 gives the next judge model if it fails). Result: `eval/judge-check.md` (the target is met; no prompt changed).
- Answers and judge replies change between runs (D-new-setup-10). The cache makes the second score of the same run give the same labels.
- A change of a prompt file changes the system or user text, so each reply is asked again (a new cost).
- Citation correctness (card RAG 5.5) uses this core (metric `citation`, §2.20). Faithfulness (card RAG 5.3) uses Ragas, not this core (§2.20).

### 2.20 Faithfulness and citation correctness (`src/ragdemo/eval/faithfulness.py`, `faithfulness_client.py`, `citations.py`, `prompts/judge_citation.txt`)
Cards RAG 5.3 and RAG 5.5. Made as an isolated component (RULES.md §6) in `~/dev/rag-eval-metrics/grounding/` (contract and result there, not in git). D-new-metrics-03: Ragas 0.4.4 with our client wrapper. Research: `docs/research/ragas-faithfulness.md`.

**Faithfulness (Part A, `faithfulness.py`).** Score = supported statements / all statements, from 0 to 1. Ragas does the method: one call splits the answer into statements, one call gives a verdict 1 or 0 for each statement against the joined passages.

```python
Create = Callable[..., ChatCompletion]   # create(**request) -> openai ChatCompletion

class Faithfulness(NamedTuple):
    value: float | None     # None when the answer has no statement (Ragas gives NaN)

def faithfulness(create, *, model, effort, max_tokens, question, answer, contexts) -> Faithfulness
```

- `create(**request)`: one Chat Completions call; the faithfulness client gives it. Its errors go to the caller as the same object, also when Ragas or `instructor` wraps them.
- Ragas `ragas.metrics.collections.Faithfulness` with `llm_factory`. Ragas gets a "shim": an `openai.OpenAI` object (key `not-used`, base URL `https://api.openai.com/v1`, `max_retries=0`) whose `chat.completions.create` calls `create`. The shim sends no request itself. `instructor.from_openai` accepts only an `openai.OpenAI` or `openai.AsyncOpenAI` object, so the shim is one.
- Rules: (1) no retry: `llm_factory(..., max_retries=0)`; a reply that does not parse is an error after exactly one call (`instructor` retries 3 times by default). (2) The shim removes `temperature` and `top_p` (D-new-setup-10; Ragas sends `temperature=1.0` for `gpt-5` to `gpt-19`). (3) Each request has `model=faithfulness_model` (`gpt-6.1-terra`, D-new-metrics-07; not the judge model of §2.19), `reasoning_effort=judge_effort` and `max_completion_tokens=faithfulness_max_tokens`. (4) The module sets `RAGAS_DO_NOT_TRACK=true` when it is imported and imports `ragas` in the function, so no usage data goes to the Ragas server. (5) Two calls for each answer, one after the other (`scorer.score`, which runs `asyncio.run`; each call runs in a worker thread). (6) A finish reason that is not `"stop"` is a `FaithfulnessError`. (7) Ragas NaN (no statement, for example a refusal) gives `Faithfulness(None)`.
- Request keys [run, T-faith-07]: exactly `model`, `messages`, `response_format` (the JSON mode of `instructor`), `max_completion_tokens`, `reasoning_effort`.
- **Errors:** `FaithfulnessError` with the text `faithfulness: <cause>`: an empty or white-space `question` or `answer`; `contexts` empty, one string, or with an empty context; a `max_tokens` that is not a positive integer; a finish reason that is not `"stop"`; a reply that Ragas or `instructor` cannot use (`faithfulness: Ragas cannot use the reply (<type>: <text>)`, the cause chained); a value that is not a number or not in [0, 1].

**Faithfulness client (`faithfulness_client.py`).** It gives `create` to `faithfulness()`.
- `FaithfulnessClient.connect(config, api_key, call_log)` makes the OpenAI client with `max_retries=0` and `timeout=judge_timeout_seconds` (RULES.md §7, D-new-libraries-06).
- `create(**request)` sends the request to `client.chat.completions.create` with no change, and writes one call log line (purpose `judge`, the model of the request, `prompt_tokens`, `completion_tokens`). It counts API calls in `calls` and cache hits in `hits`.
- **Cache:** `cache/faithfulness/<sha256>.json` (git-ignored), the reply as JSON. The key is the SHA-256 of the request as sorted JSON, without `max_completion_tokens` and `max_tokens` (the limit changes only whether a reply is complete). A reply with a finish reason that is not `"stop"` is returned (the shim stops on it) and is not cached. A reply in the cache costs no call and no call log line.
- An API error goes to the caller with no change; no call log line, no cache file.
- **Errors:** `FaithfulnessClientError` with the text `faithfulness_client: <cause>`: a cache file that is not a reply (the text names the file; delete it to ask again); a reply with no token usage (it cannot go into the call log; not cached).
- A complete reply that Ragas cannot use is cached, so a new score stops in the same way with no cost. To ask again, delete the cache file that the last `faithfulness_client` log line names.

**Citations (Part B, `citations.py` and the judge metric `citation`).**

```python
class Citation(NamedTuple):
    number: int        # the n of the marker; 0 for a cited URL that is not in the sources
    url: str | None    # sources[n - 1]["url"], or None when n is not in the source list
    claim: str         # the sentence without markers

def parse_citations(answer: str, source_urls: list[str], cited: list[str]) -> list[Citation]
def judge_citation(complete, prompt, *, claim, passage, judge_reason_max_chars=300) -> Judgement   # judge.py, §2.19
```

- A citation is a marker `[n]` or a list `[n, m]` (`[1,2]`, `[1][2]` and `[1] [2]` are two markers). `n` is a whole number from 1 and points to `sources[n - 1]` (the fix4 format, brief §5.4). Other text in square brackets (`[note]`, `[1-3]`, `[1.]`, `[ 1 ]`) is not a citation and stays in the claim.
- The claim is the sentence that holds the marker. The answer is split into lines; a list prefix at the start of a line (`- `, `* `, `+ `, `1. `, `1) `) is removed; each line is split after `.`, `!` or `?` and white space. The markers are removed from the claim, white space is made one space, and a space before `.`, `,`, `;`, `:`, `!`, `?` is removed.
- A sentence with no other words (no word, or only "source(s)", "reference(s)" or "citation(s)", any case) gives its markers to the sentence before it, for example a line `Sources: [1] [2]`. A marker at the start of a sentence with other words belongs to that sentence. A marker with no other words and no sentence before it is a `CitationError`.
- One `Citation` for each (claim, number) pair, in the order of the answer; the same pair two times is one citation.
- **Check against `cited`** (§2.2): the URLs of the markers that are in the source list, in the order of the first marker, with no repeat, must be the URLs of `cited` that are in the sources, in the same order; else `CitationError`. Two sources with the same URL give one URL. Each `cited` URL that is not in the sources is returned after the marker citations as `Citation(0, url, "")`.
- Judge metric `citation`, labels `supported` (the passage states each fact of the claim, with the region when the claim names one) and `not_supported`. Prompt `prompts/judge_citation.txt`, fields `claim` and `passage`, the prompt form of §2.19.
- **Errors:** `CitationError` with the text `citations: <cause>`: a marker number 0; a marker with no sentence before it; a difference with `cited` (the text gives both lists). `judge_citation` has the errors of §2.19 (`judge: citation: <cause>`).

**In the score (§2.18), answerable questions only:**
- `faithfulness`: `{"value": <0 to 1>, "cause": null}`; or `{"value": null, "cause": "no statements"}` (Ragas NaN); or `{"value": null, "cause": "no sources"}` when the answer has no source (no call). `null` for an unanswerable question.
- `citations`: `{"citations": N, "supported": N, "pairs": [{"number", "url", "claim", "label", "reason"}]}`. A citation with `number` 0 or `url` `null` is `not_supported` with no judge call (the reason says why); each other citation gets `judge_citation` with the `text` of `sources[number - 1]`. `null` for an unanswerable question.
- Summary: the mean faithfulness of the answers with a value and the number of answers with no value by cause; the answers with one citation or more of the answerable answers; the supported citations of all citations (`none judged` when there is no citation).
- A `FaithfulnessError`, a `FaithfulnessClientError`, a `CitationError`, a `JudgeError` or a `JudgeClientError` stops the score with `score: <id>: <cause>`.
- "Answers with a citation" counts the answers with one marker or more; a cited URL that is not in the sources (number 0) is a citation (`not_supported`) but not a marker.

**Integration (RULES.md §6 step 4).** The contract test T-score-24 gives each dev question, `config/eval.yaml` and the four prompt files to `score.grounding_question` with a fake judge and a fake scorer. The model test T-faithclient-07 sends one real call pair.

**Limits:**
- `Faithfulness` gives only the score, not the statements and the verdicts (Ragas 0.4.4 returns only the value). To see them, read the cached replies in `cache/faithfulness/`.
- Faithfulness does not tell if an answer is correct: an answer that repeats a passage of the other region is faithful and wrong.
- The verdict step is literal, more with `gpt-6-luna` than with `gpt-6.1-terra` (D-new-metrics-07). [run, 2026-12-03, T-faithclient-07] With `gpt-6-luna`, the answer "you get one uninterrupted 20 minute rest break" against the passage "workers have the right to one uninterrupted 20 minute rest break" got the verdict 0 two times (a right to a break does not guarantee that the person receives it); in the first run, the statement also took "in England" from the question. [run, 2026-12-03, `logs/commands/159-faith-compare.txt`] On the 12 answerable dev answers (214 statements), with the same statements, the verdicts of `gpt-6-luna` medium, `gpt-6-luna` high and `gpt-6.1-terra` medium differed on 22 statements. The owner labelled them blind (20 labelled, 2 unsure): agreement 9, 6 and 14 of 20. Of the 6 differences between `gpt-6.1-terra` and the owner, 4 are statements of general advice that the passages do not state and that `gpt-6.1-terra` marked as supported. So `gpt-6.1-terra` is less strict, and it can accept general advice. The sample is small and the owner was unsure of some labels; card RAG 5.9 checks the judge again. [run, 2026-12-04, `eval/judge-check.md`] Card RAG 5.9 labelled a sample of 30 statements of the committed score. On that sample, `gpt-6.1-terra` was the stricter labeller: it refused facts of the question.
- A marker after the period and before the next sentence on the same line (`Text. [1] Next text.`) belongs to the next sentence. The fix4 prompt must put each marker before the period or at the end of the line.
- The sentence split also splits after an abbreviation (`e.g. `, `Mr. `).
- A label and a verdict are the opinion of one model. Card RAG 5.9 checks the judge labels by hand on dev. `judge_citation.txt` was not run with a model before the baseline (the baseline has no citation).
- A change of the Ragas version can change its prompts. The version is pinned (`ragas==0.4.4`; `instructor` 1.18.0 in `uv.lock`).
- The Ragas import gives one `DeprecationWarning` of `langchain-community` (not from this project).

### 2.21 Results table and comparison (`src/ragdemo/eval/table.py`)
Card RAG 5.8. Made as an isolated component (RULES.md §6) in `~/dev/rag-eval-metrics/tables/` (contract and result there, not in git). The table functions do no file I/O; the command at the end of the module reads and writes the files.

**Inputs:** the lines of `scores.jsonl` (§2.18, §2.20) and of `outputs.jsonl` (§2.2, §2.12; only `id`, `result.cost_usd`, `result.latency_ms` and `first_text_ms`), and `run.json` (§2.12). `first_text_ms` must be a number of 0 or more when it is there; a run with the key in some lines only is a `TableError` (`table: first_text_ms is in some outputs lines only`). A "not measured" cell has no value and no `whole`, so a comparison shows no row when both sides are "not measured", and `—` as delta when one side is.

**Groups and metrics.**

Groups (the columns), in this order: `overall`, `single`, `trap`, `multi`, `unanswerable`. A group holds the lines of its kind; `overall` holds all lines.

Metrics (the rows), in this order. "Of" gives the lines of the group that the metric counts. A metric with no line to count in a group is "not applicable" (`—`, "Text of the cells") when the metric is not defined for that kind, and "none judged" when it is defined but the group has no counted line.

| Key | Name in the table | Value | Of | Defined for |
|---|---|---|---|---|
| `questions` | Questions | the number of lines | each line | each group |
| `hit_page` | Hit@4 (page) | lines with `hit.page_hit` true / lines | lines with `hit` not null | answerable kinds |
| `hit_section` | Hit@4 (section) | lines with `hit.section_hit` true / lines | lines with `hit` not null | answerable kinds |
| `all_sections` | All gold sections@4 | lines with `hit.all_sections` true / lines | lines of kind `multi` | `multi` (and `overall`) |
| `correctness` | Correctness (mean) | mean of the scores (1, 0.5, 0) | lines with `correctness` not null | answerable kinds |
| `correctness_labels` | Correct / partial / wrong | the three counts | the same | answerable kinds |
| `refusal_correct` | Correct refusals | lines with label `refused` / lines | unanswerable lines | `unanswerable` (and `overall`) |
| `refusal_labels_unanswerable` | Refused / hedged / answered (unanswerable) | the three counts | unanswerable lines | `unanswerable` (and `overall`) |
| `refusal_false` | False refusals | lines with label `refused` / lines | answerable lines | answerable kinds |
| `wrong_region` | Wrong-region answers | lines with `region.label` `wrong_region` / lines | lines with `region` not null | `trap` (and `overall`) |
| `other_region_sources` | Other-region sources (mean) | mean of `other_region_sources` | lines with it not null | `trap` (and `overall`) |
| `faithfulness` | Faithfulness (mean) | mean of `faithfulness.value` | lines with a `faithfulness` value not null | answerable kinds |
| `faithfulness_no_value` | No faithfulness value | the count of lines with value null, by cause | lines with `faithfulness` not null | answerable kinds |
| `cited_answers` | Answers with a citation | lines with one pair of `number` 1 or more / lines | lines with `citations` not null | answerable kinds |
| `supported_citations` | Supported citations | sum of `citations.supported` / sum of `citations.citations` | lines with `citations` not null | answerable kinds |
| `cost_mean` | Cost per question (mean, USD) | mean of `cost_usd` | each line | each group |
| `latency_p50` | Latency p50 (ms) | the 50th percentile of `latency_ms` | each line | each group |
| `latency_p95` | Latency p95 (ms) | the 95th percentile of `latency_ms` | each line | each group |
| `first_text_p50` | First words p50 (ms) | the 50th percentile of `first_text_ms` (D-new-fixedv2-07 item C); "not measured" for a run before item C | each line | each group |
| `first_text_p95` | First words p95 (ms) | the 95th percentile of `first_text_ms`; "not measured" for a run before item C | each line | each group |

- "Answerable kinds": `single`, `trap`, `multi`, and `overall`. "(and `overall`)": the metric is also in `overall`, with only the lines that it counts.
- Percentile: linear interpolation between the closest ranks (`numpy.percentile(values, q)` with its default method, `linear`). Rounded to a whole number of milliseconds.
- These rules give the same numbers as the score log (`score.py`, `summarize` and `_log_summary`). The integration test checks this on the sample run.

**Interface (module `table.py`).**

```python
class Cell(NamedTuple):
    value: float | None        # the number (a rate, a mean, a count, a percentile); None for "not applicable" and "none judged"
    part: float | None         # the numerator of a rate or the sum of a mean; None when not used
    whole: int | None          # the number of lines counted; None for "not applicable"
    counts: dict[str, int] | None   # the label counts of a "labels" row (correctness_labels, refusal_labels_unanswerable, faithfulness_no_value); else None
    text: str                  # the text of the Markdown cell ("Text of the cells")

Table = dict[str, dict[str, Cell]]       # metric key -> group -> Cell, in the order of "Groups and metrics"

def build_table(scores: list[dict], outputs: list[dict]) -> Table
def render_markdown(table: Table, *, title: str, run: dict) -> str
def render_csv(table: Table) -> str

class Delta(NamedTuple):
    a: Cell
    b: Cell
    delta: float | None        # b.value - a.value; None when one value is None or the row is a "labels" row
    text: str

def compare_tables(table_a: Table, table_b: Table) -> dict[str, dict[str, Delta]]
def render_compare_markdown(comparison, *, title: str, run_a: dict, run_b: dict) -> str
def render_compare_csv(comparison) -> str
```

- `build_table` gets the parsed lines (dictionaries). It does no file I/O. `render_*` return text; the command writes the files.
- `run`, `run_a`, `run_b`: the parsed `run.json`. The Markdown header gives `version`, `set`, `git_commit` (the first 7 characters), `started_at`, `finished_at`, and `forced`.

**Text of the cells.**

- A rate: `0.750 (9/12)`. A mean: `0.643 (12)` (the number of lines in brackets). Correctness mean and faithfulness mean: 3 decimals. Cost: `$0.000655` (6 decimals). A percentile: `2953`. A count row: `9 / 0 / 3` in the label order of §2.18; `faithfulness_no_value`: `0` when there is none, else for example `1 no statements, 1 no sources`. `questions`: `15`.
- Not applicable: `—` (U+2014). None judged: `none judged`.
- Delta: a rate or a mean gives a signed number with 3 decimals (`+0.250`, `-0.083`, `+0.000`); cost 6 decimals; a percentile a signed whole number. A "labels" row, a row with one side `—` or `none judged`, and `questions` give `—` (the `questions` row shows `15 → 15`).
- Markdown table: the first column is the name of "Groups and metrics"; then one column for each group. The comparison table: one row for each metric and group with a value (`Metric | Group | <A> | <B> | Delta`), in the order of "Groups and metrics".
- CSV (RFC 4180, header row, `\n` line ends, no index column): table: `metric,group,value,part,whole,text`; comparison: `metric,group,a_value,b_value,delta,a_text,b_text`. An empty field for `None`. Numbers as Python `repr` of the float or int (full precision).

**Errors.**

`TableError` with the text `table: <cause>`:
- a line with no `id`, or the same `id` two times (in `scores` or in `outputs`);
- the ids of `scores` and `outputs` are not the same set (the text gives the ids that differ);
- an unknown `kind`; a known kind with a key that must be an object and is `null`, or the reverse (§2.18);
- an unknown label; a `faithfulness.value` that is not a number in [0, 1] when not null; a `cost_usd` or `latency_ms` that is not a number of 0 or more; `citations.supported` greater than `citations.citations`;
- no line.

`compare_tables`: `TableError` when the two tables do not have the same `questions` count in each group (the runs are not on the same question set). The integration also checks that the two runs have the same `set` and the same `questions_sha256`.

**Points that the component contract did not give (accepted at integration, D-new-metrics-08):**
1. `value` of a labels row (`correctness_labels`, `refusal_labels_unanswerable`, `faithfulness_no_value`) is `None`; the counts are in `counts`, and `whole` is the number of lines counted.
2. `whole` of `supported_citations` is the number of citations (so `value` = `part` / `whole`); no citation gives `none judged` with `whole` 0.
3. The `questions` row of a comparison has `delta` `b - a` (always 0) and the text `—`; the A and B columns show the two counts.
4. A comparison has one row for each metric and group that is not `—` on both sides. A cell that is `none judged` on both sides has a row.
5. The comparison columns are `A: <version>` and `B: <version>` (the two runs can have the same version).
6. A percentile is rounded with Python `round()` (an exact `.5` goes to the even number).
7. The `value` of a percentile and its delta are `int`.
8. The Markdown run header is a list (`- Version: …`); `forced` is JSON (`false`, `true`). The comparison gives the two run headers in one table.
9. More input errors, all `table: <id>: <cause>`: `answerable` that does not agree with `kind`; a faithfulness `cause` that does not agree with the value; `citations.citations` or `supported` that is not a whole number of 0 or more; an unknown label of a citation pair; an outputs line with no `result`; `other_region_sources` of a trap line that is not a number of 0 or more.
10. Not checked: the types of the `hit` fields and of `pairs[].number`. A missing key gives a `KeyError` (still loud).

**Command:**
- `uv run --locked python -m ragdemo.eval.table <version> <set>` (`make table`): reads `results/<version>/<set>/run.json`, `scores.jsonl`, `outputs.jsonl`; writes `table.md` (title `Results: <version> on the <set> set`) and `table.csv` next to them (each with `write_atomic`).
- `uv run --locked python -m ragdemo.eval.table --compare <A> <B> <set>` (`make compare A=… B=… SET=…`): writes `results/compare/<A>_vs_<B>_<set>.md` and `.csv`. The two runs must have the same `set` and `questions_sha256`, else `TableError` `table: compare: <A> and <B> have a different <key> (…)`.
- On the test set (card RAG 8.2, PLAN.md R-09, D-new-final-01): `make compare A=baseline B=fixed SET=test` writes the published comparison `results/comparison.md` and `results/comparison.csv`, not a file in `results/compare/`. Only `baseline` and `fixed` run on test (R-08, `TEST_VERSIONS` of §2.12), so each other pair on test is a `TableError` `table: compare: the test set compares only baseline and fixed, in this order (R-08); not <A> and <B>`, before a file is read.
- `make eval VERSION=… SET=…`: `make run`, then `make score`, then `make table`. Saved answers and cached judge replies cost no call.
- Errors of the command (`TableError`, exit code 1): `table: <file label>: file not found`; `table: <file label>: line <n> is not JSON (…)`; `table: <file label>: line <n> is empty`; `table: results/<version>/<set>/run.json: not a correct run record: …` (the `RunRecord` of §2.12); `table: results/<version>/<set>: the run is not complete` (`finished_at` null). Wrong arguments print the usage and give exit code 2 (§2.5).
- `results/compare/` goes into git (D-new-metrics-04).

**Integration (RULES.md §6 step 4).** T-table-24 checks the overall cells of the sample run against `score.summarize` (§2.18) and the percentiles against `numpy.percentile`. The sample files are in `tests/data/table/` (dev only; the answer text cut, no source text).

**Limits:**
- The table shows what `scores.jsonl` holds. It does not check the labels again.
- A mean of a small group has a large spread (dev: 12 single, 8 trap, 7 multi, 7 unanswerable since card RAG 3.10; 9 trap from card RAG 3.9; 5, 4, 3 and 3 before). The README gives the group sizes.

### 2.25 Local API (`src/ragdemo/app.py`)
Card RAG 9.1 and 9.4. FastAPI with uvicorn (D-new-app-01). Not an isolated component (D-new-app-03).
- **Start:** `make app` = `uv run --locked uvicorn ragdemo.app:create --factory --host 127.0.0.1`. uvicorn prints `Uvicorn running on http://127.0.0.1:8000` (the uvicorn default port). The server binds only to `127.0.0.1` (PLAN.md R-15). There is no deploy.
- **`create(answer=None, stream=None)`:** makes the app around one `answer` function (§2.2) and one `stream` function (§2.37). With no function: `pipeline.answer` for `/ask` (no retry, as the eval) and `pipeline.answer_stream` with `Retry.load()` for `/ask/stream` (§2.37, D-new-app-07). The tests give the fake pipeline (`tests/fake_pipeline.py`, `tests/test_stream.py`).
- **`POST /ask`:** body `{"question": str, "region": "GB" | "NI" | null, "version": str}`. `region` and `version` are optional (defaults `null` and `"fixed"`). The result is exactly the `answer()` result (7 keys), checked with `check_result` (D-new-app-04). The question goes as JSON, never through a shell.
- **`POST /ask/stream`** (card RAG 9.5): the same body as `/ask`. The reply is `application/x-ndjson`: one JSON event on each line (§2.37). The page uses this route.
- **`GET /pages`:** `{<page url>: {"title", "region"}}` for each row of `data/manifest.csv`. The page uses it for the title and the region badge of a source card.
- **`GET /health`:** `{"status": "ok"}`. **`GET /`:** the page `app/index.html` (§2.26).
- **Errors** (the body is `{"detail": <text>}`). `/ask` has no retry. The API calls of `/ask/stream` retry before the error (§2.37):
  - HTTP 422: an `AnswerInputError` (its text `pipeline: …`), or a body that does not agree with the request model (FastAPI gives a list of the problems).
  - HTTP 502: `SettingsError`, `CostsError`, `EmbedError`, `GenerateError`, `ContractError` or `AppError` (`app: data/manifest.csv: file not found`, from `GET /pages`) with its text (`<module>: <cause>`); an `openai.APIError` or an `anthropic.APIError` (for example a timeout after `api_timeout_seconds` or no connection) as `<sdk>: <error class>: <cause>` (D-new-app-05).
  - HTTP 500: each other error. uvicorn logs its traceback.
  - `/ask/stream`: an error before the first event gives the status above. A stream with no event gives HTTP 502 `app: the answer stream gave no event`. An error after the first event is the last line `{"type": "error", "detail": <text>}` (the status is already 200, §2.37).
- **Limits:** each `/ask` call builds the pipeline again (§2.16), so `latency_ms` includes the load of the index. There is no cache in the app. Each `/ask` call costs money (§2.7). One uvicorn process; a second question waits in the thread pool of FastAPI.

### 2.26 Ask page (`app/index.html`)
Cards RAG 9.2 and 9.3. One static HTML file with plain JavaScript and no build step (D-new-app-02). It loads no file from an other site.
- **Form:** the question, the region (Not stated, GB, NI) and the version: Fixed v2 (`fixed-v2`, the first choice, D-new-fixedv2-12), Fixed v1 (`fixed`), Baseline, or "Baseline and fixed v2, side by side". The choices are the versions of `app_versions` (§5.6) and "both" (T-app-07; card RAG 12.10). "Both" sends two `/ask/stream` calls (`baseline` and `fixed-v2`) at the same time and shows the results in two columns.
- **Answer column:** the version name; the answer text, with each `[n]` as a link to source card n (an `[n]` with no source card n stays text); in a citation group `[n, m, …]` (`fixed-v2` writes them, card RAG 12.10) each number is a link to its source card, and the brackets and separators stay text, so the text of the answer does not change (T-app-08); a small line `$<cost_usd> · <latency_ms> ms · <tokens> tokens`; the numbered source cards: the region badge as text (`GB` or `NI`), the page title, the passage and a link: "Open the section" (the `section` URL) or "Open the page" (the `url`, when `section` is empty).
- **Page of a source:** the `/pages` entry of the source `url`, else the entry whose URL and `/` start the source `url` (a GOV.UK guide part; the page match rule of §2.17). A source on no page shows its URL in place of the title, with no badge.
- **Stream** (card RAG 9.5, §2.37): the page asks `POST /ask/stream` for each version and reads the lines as they come. "Finding the sources…" until the `sources` event; then the source cards and the wait text of the version until the first `text` event: "Thinking… The model thinks before it writes, so the first words take a few seconds." for `baseline` and `fixed`, "Writing the answer…" for `fixed-v2` (no thinking, §2.38; card RAG 12.10); then the text as it comes (citations as plain text); at the `result` event, the full answer column below. An `error` event, or a stream that breaks (`The answer stream stopped: <cause>`; the page then cancels the reader), replaces the answer with the error state and keeps the source cards. A stream that ends with no `result` or `error` shows "The answer stream stopped before the result."
- **States:** loading (the button is disabled and shows "Answering…"); not covered (`refused` true: the answer text in its own colour and border); error (`HTTP <status>: <detail>`, "API not reachable" when the request fails, or "The page cannot show this result: <cause>"). When `GET /pages` fails, the page shows the error and the form does not ask. The page has no timeout of its own (D-new-app-05).
- **Footer:** exactly "Contains public sector information licensed under the Open Government Licence v3.0." (PLAN.md R-11). No logo and no image (PLAN.md §7).
- **Limits:** the baseline prompt does not ask for `[n]` citations, so a baseline answer has no citation links. The version "fixed" has the baseline code until milestone 7, so the two columns show two answers of the same pipeline until then.

### 2.30 Section chunker, fix1 (`src/ragdemo/index/chunk.py`, `config/fix1.yaml`)
Card RAG 7.1. The fixes are cumulative: fix2 = fix1 + fix 2, and so on to fix4 (cards RAG 7.2 and 7.6). Section numbers from §2.30 keep away from the evaluation sections (§2.18 to §2.24).
- **Selection:** `chunker: sections` in the config (§5.5). `chunker: fixed` is the baseline chunker of §2.11, with no change.
- **Input:** `load_corpus()` (§2.8). Each `CorpusSection` also has `title` (the page title), `heading`, `level` (1 to 3) and `url` (the section URL, that is the guide part) from `data/processed/`. A level outside 1 to 3 stops the load with `QuestionsError`.
- **Code:** `SectionChunker(encoding, size, minimum).chunk(page_url, sections)`, with `size` = `chunk_size_tokens` and `minimum` = `chunk_min_tokens`.
- **Steps for each page, in section order:**
  1. The heading path of each section: the page title, the last h2 heading, the h3 heading. A level 1 section has only the title.
  2. A section with no text is not used.
  3. A section with fewer than `chunk_min_tokens` tokens joins the next section. A small last section joins the group before it.
  4. Each section of a group is split alone: its text (a section after the first of its group starts with its heading and a new line), cut at paragraph borders (an empty line) when it has more than `chunk_size_tokens` tokens. A paragraph that is too long is cut at line borders. A line that is too long is cut in token windows with no overlap (§2.11).
  5. The pieces of a group are packed in order into parts of at most `chunk_size_tokens` tokens, with an empty line between two pieces.
  6. The text of each chunk is the header `[<region>] <title> › <h2> › <h3>` of the section that its part starts with, an empty line and the part.
- **Output:** `data/index/fix1/chunks.jsonl`. Each line: `chunk_id` (`<page url>#chunk-NNN`), `url` (the section URL), `text`, `title`, `section` (the gold-source form `<section url>#<anchor>` of the section that the part starts with, D-new-parser-11) and `region`. A baseline chunk has no `title`, `section` or `region` key, so the baseline file does not change.
- **Use:** `VectorIndex.search` gives the `section` of each hit, and `answer()` puts it in `sources[].section` (§2.2). A baseline hit gives `""`.
- **Errors:** `ChunkError` `chunk: <page url>: the page has no text`; `ChunkError` `chunk: <page url>: a section has no title or heading` and `chunk: <page url>: <section> has no section URL` (only for a `CorpusSection` made without `load_corpus`); `ChunkError` `chunk: the chunker 'sections' needs chunk_min_tokens`.
- **Limits:**
  - On `corpus-v1`, fix1 gives 437 chunks from 602 sections: 232 GB, 205 NI. The body of each chunk is 500 tokens or fewer (at most 498); with its header, a chunk is at most 526 tokens [run, 2026-12-04]. D-new-libraries-01 expected more than 602 vectors; the join of small sections gives fewer.
  - A part that holds the end of one section and the start of the next has the header and the `section` of the first one. The section hit metric (§2.17) compares texts, not this key, so it is not changed.
  - A part cut from a long paragraph keeps the paragraph separator of the outer level. A line of a cut list can then follow an empty line in place of a line break. No text is lost.

### 2.31 Region filter, fix2 (`src/ragdemo/retrieve/region.py`, `config/fix2.yaml`)
Card RAG 7.2. fix2 = fix1 + this (D-new-fixes-01).
- **Selection:** `region_filter: true` (§5.5). The config refuses it with the chunker `fixed`, because only section chunks have a region.
- **Asker region:** `RegionRules.asker(question, asker_region)`:
  1. the `asker_region` parameter of `answer()` (§2.2), when it is `GB` or `NI`;
  2. else the one region whose place names are in the question (`RegionRules.detect`);
  3. else no region, and the retrieval has no filter.
- **Rules of `detect`:** whole words. The place names of each region (`RegionRules.PLACES`: the region names and the main towns) are matched in any case. The codes `NI` and `GB` are matched only in upper case. `NI number` and `NI contributions` (National Insurance) are not a region. A question with places of both regions, or with no place, has no region. "Bangor" and "Newcastle" are not in the list, because there is a Bangor in Northern Ireland and in Wales, and a Newcastle in Northern Ireland (County Down) and in England.
- **Filter:** `VectorIndex.search(vector, count, region)` keeps only the chunks of `region` (a boolean mask, D-new-libraries-01), then takes the `count` best. With no region, each chunk.
- **Errors:** `EmbedError` `embed: a region filter needs chunks with a region (chunker 'sections')`; `SettingsError` for `region_filter` with the chunker `fixed`.
- **Limits:**
  - The place list is short. A question that names a smaller town only has no region, so it gets no filter (the same as the baseline).
  - The questions of the dev set give `asker_region`, so the dev run tests the parameter path, and the unit tests (T-fix2-03) test the rules. The test set is not used to make the list (R-08, test-set discipline).
  - The filter cannot help an asker in one region whose answer is on a page of the other region. In `corpus-v1`, each page is GB or NI.

### 2.32 Hybrid search, fix3a (`src/ragdemo/retrieve/keyword.py`, `src/ragdemo/retrieve/hybrid.py`, `config/fix3a.yaml`)
Card RAG 7.3. fix3a = fix2 + this (D-new-fixes-01). Keyword search: SQLite FTS5 of the Python standard library (D-new-libraries-02, PROPOSED; the test result is in the decision).
- **Selection:** `fusion_candidates` and `fusion_k` are numbers (§5.5). `pipeline.assemble(config, vector, generator)` makes the parts that the config selects; `build(version)` and the unit tests both use it.
- **Keyword index:** `KeywordIndex(chunks)` makes an FTS5 table in memory (`text`, `region UNINDEXED`), one row for each chunk, in the order of `chunks.jsonl`. It is made again for each `answer()` call, from the chunks of the vector index (no second file) (the app makes it one time at the start, §2.39). The connection allows each thread (`check_same_thread=False`). A lock lets one search run at a time. So the request threads of the app can share one index (T-fix3a-10).
- **Query:** each word of the question (`\w+`, lower case, each word one time) in double quotes, joined with `OR`. So quotes, hyphens and the words `AND`, `OR`, `NEAR` are plain words, and a full question matches the chunks that hold any of its words. A question with no word gives no keyword result.
- **Keyword search:** `search(question, count, region)`: the `count` rows with the best `bm25()` (FTS5 `k1` 1.2, `b` 0.75), then the row order; only the rows of `region` when it is given.
- **Fusion:** `HybridRetriever.retrieve(question, count, region)`: the top `fusion_candidates` of the vector search and of the keyword search, both with the region filter of fix2. Each chunk gets the sum of `1 / (fusion_k + rank)` over the lists that hold it (rank 1 is the best). The result is the `count` (`top_k`) chunks with the highest sum, then the chunk order. The `score` of each hit is the fused score. The API calls are the calls of the vector search (the question embedding); the keyword search makes no call.
- **Errors:** `KeywordError` `keyword: a region filter needs chunks with a region (chunker 'sections')`; `SettingsError` when only one of the two values is a number, or when `fusion_candidates` is smaller than `top_k`.
- **Limits:** `bm25()` has fixed `k1` and `b`. The SQLite version comes from the Python build (3.53.1 with Python 3.15.2 on the contributor's laptop). The fused score has no meaning across questions; only its order is used.

### 2.33 Rerank, fix3b (`src/ragdemo/retrieve/rerank.py`, `prompts/rerank.txt`, `config/fix3b.yaml`, `config/fix3b-top6.yaml`)
Card RAG 7.4. fix3b = fix3a + this (D-new-fixes-01). The reranker is the answer model (D-new-libraries-03, PROPOSED; its test is a model test for the owner, T-fix3b-09).
- **Selection:** `rerank_model` and `rerank_candidates` are set (§5.5). `Pipeline` makes the `Reranker` with the Anthropic client and the call log of the generator, so the rerank call has the same client settings (no retry, `api_timeout_seconds`) and the same call log.
- **Steps of `Pipeline.retrieve`:** the retriever (§2.32) gives `rerank_candidates` chunks; `Reranker.rerank(question, hits, top_k)` sends one request and keeps the first `top_k` in its order. With no rerank model, the retriever gives `top_k` chunks.
- **Request:** `model=rerank_model`, `max_tokens=answer_max_tokens`, `output_config={"effort": answer_effort, "format": {"type": "json_schema", "schema": {"ranking": [int]}}}` (structured output [reported, Anthropic API skill, 2026-12-04]), the system paragraph of `prompts/rerank.txt` and one user message: the passages as `[1] <text>` … `[n] <text>` in fused order, then the question. The prompt asks for every passage number, best first, and says that a passage of the wrong region helps less. No `temperature` (D-new-setup-10).
- **Output:** the hits in the order of `ranking`, the first `top_k`, and the `rerank` call (§2.7). `answer()` adds its tokens and cost to `tokens` and `cost_usd` (§2.2).
- **Errors** (`RerankError`, `rerank: <cause>`; the paid call is in the call log before the error; no fallback, RULES.md §7, D-new-fixes-04):
  - `rerank: the ranking stopped with '<stop_reason>', not 'end_turn'`;
  - `rerank: the reply is not a JSON ranking (<error class>)`;
  - `rerank: the ranking <ranking> does not give each passage number 1 to <n> exactly one time` (a missing, repeated, out-of-range or non-integer number);
  - `rerank: the config has no rerank_model`.
  With no candidate, there is no call and no hit.
- **fix3b-top6:** the same pipeline with `top_k` 6 (card RAG 7.4: "try top-6 for multi-page questions and record both"). It is its own version, so the runner, the cache and the results keep the two runs apart. It needs its own index folder (`make chunk VERSION=fix3b-top6`, `make index VERSION=fix3b-top6`; the embedding cache makes the second index free).
- **Limits:** the model can give a different order on each run (D-new-setup-10, D-new-libraries-03 weak points). One call holds the 20 candidates: about 3,000 input tokens for fix1 chunks (mean 149 tokens, §2.30) [run, 2026-12-04], at USD 0.10 for each 1M input tokens. The rerank cost and latency are in the call log with the purpose `rerank`.

### 2.34 Grounded answer, fix4 (`src/ragdemo/generate/grounded.py`, `prompts/fixed.txt`, `config/fix4.yaml`)
Card RAG 7.5. fix4 = fix3b + this (D-new-fixes-01). The reply has no fallback parser (D-new-fix4-01, PROPOSED).
- **Selection:** `prompt: grounded` (§5.5). `pipeline.generator_type(config)` gives `GroundedGenerator` for it and `BaselineGenerator` (§2.15) for `baseline`. `GroundedGenerator` is a `BaselineGenerator` with its own prompt file and reply parser; it uses the same client settings, request code and call log line (`BaselineGenerator.request`).
- **Prompt** (`prompts/fixed.txt`): the system paragraph says to use only the numbered sources. The user message has the chunks as `[1] <text>` … `[n] <text>` (each fix1 chunk starts with its region header `[GB]` or `[NI]`), the question, and the rules:
  - use only the facts in the sources;
  - a citation after each claim: `[n]`, or `[n, m]` for two sources, before the full stop of the sentence or at the end of the line of a list item, never after the full stop (the citation form of the score, §2.20 Part B);
  - say which region the answer applies to; for a place in the question, use the sources of its region;
  - when the sources do not hold the answer, `refused` true and exactly `This isn't covered by these documents.` (`REFUSAL_TEXT`, §2.2);
  - else `refused` false.
- **Request:** as §2.15, with `output_config={"effort": answer_effort, "format": {"type": "json_schema", "schema": {"answer": string, "refused": boolean}}}` (structured output, D-new-fix4-01).
- **Reply:** the JSON of the text block. `answer` is a text that is not empty (white space at the start and the end removed); `refused` is `true` or `false`.
- **Markers:** each `[n]` or `[n, m, …]` (digits only, so `[GB]` is not a marker). The source numbers in the order of their first use, each one time.
- **Result of `answer()`** (§2.2): `answer` is the reply text with its markers; `cited` is the `url` of the source of each marker number, in that order, each URL one time (two chunks of one URL give one entry); `refused` is true only for the exact refusal text, and then `cited` is `[]`.
- **Errors** (`GenerateError`, `generate: <cause>`; the paid call is in the call log before the error; no fallback, RULES.md §7):
  - `generate: the answer stopped with '<stop_reason>', not 'end_turn' (…)`;
  - `generate: the reply is not the JSON answer (<error class>)` (no JSON, or no `answer` or `refused` key);
  - `generate: the reply needs a text 'answer' and a true or false 'refused'`;
  - `generate: the answer has no text`;
  - `generate: 'refused' is True, but the answer is not the refusal text` (and the opposite case);
  - `generate: the answer cites source <n>, but there are <count> sources`.
- **Limits:**
  - The code does not check that each claim has a citation, that a citation is before the full stop, or that the answer names the region. The prompt asks for these; the citation score (card RAG 5.5) and the judge (§2.19) measure them.
  - A refusal in other words with `refused` false is a normal answer for the code; the refusal metric gives it the judge label (D-new-eval-04).
  - Structured output for `claude-haiku-5-5` is not tested yet [unknown]; the model test T-fix4-08 tests it.

### 2.35 Grounded answer v2, fix5 (`src/ragdemo/generate/grounded.py`, `prompts/grounded-v2.txt`, `config/fix5.yaml`, `config/fix5-top8.yaml`)
Card RAG 7.6, D-new-fixedv1-01. fix5 = fix3a + this (no reranker, D-new-libraries-03).
- **Selection:** `prompt: grounded-v2` (§5.5). `pipeline.generator_type(config)` reads the table `pipeline.GENERATORS` (`baseline`, `grounded`, `grounded-v2`) and gives `GroundedV2Generator`.
- **Class:** `GroundedV2Generator` is `GroundedGenerator` (§2.34) with the prompt file `prompts/grounded-v2.txt`. The request, the JSON reply, the markers, the result and the errors are those of §2.34.
- **Prompt:** each line of `prompts/fixed.txt`, in the same order, plus two rules after the citation rule (`eval/ablation.md` §6):
  - one fact in each sentence or list item, with the number of the source that states it; no sentence with facts of two different sources; a fact that two sources state cites both (cause B);
  - a condition, an exception or a limit that a source gives for a rule goes with the rule; no condition, exception or word that the source does not give (cause C).
- **Limits:** `prompts/fixed.txt` does not change, so the committed fix4 results stay those of their prompt. The run record of the runner (§2.12) holds the sha256 of the config file and the git commit, not the sha256 of the prompt file: a change of `prompts/grounded-v2.txt` after a run is a new commit, and that version runs again from the start (`FORCE=1`).

### 2.36 Grounded answer v3, fix7 (`src/ragdemo/generate/grounded.py`, `prompts/grounded-v3.txt`, `config/fix7.yaml`)
Card RAG 7.9, D-new-fixedv1-12. fix7 = fix5-top8 + this.
- **Selection:** `prompt: grounded-v3` (§5.5); `pipeline.GENERATORS` gives `GroundedV3Generator`.
- **Class:** `GroundedV3Generator` is `GroundedGenerator` (§2.34) with the prompt file `prompts/grounded-v3.txt`; request, reply, markers and errors as in §2.34.
- **Prompt:** each line of `prompts/grounded-v2.txt` (§2.35), plus one rule after the rule on conditions: each option, step to take first, time limit and document that the sources give for the question; not only the first rule; no fact that the question does not need (`eval/ablation.md` §2.8, the partial answers).

### 2.37 Streaming and retries of the app (`src/ragdemo/pipeline.py`, `src/ragdemo/generate/`, `src/ragdemo/retry.py`, `src/ragdemo/app.py`, `config/app.yaml`)
Card RAG 9.5. PLAN.md R-17. D-new-app-07, D-new-app-08, D-new-app-09. The app uses this section; since D-new-fixedv2-07 item C, the eval runner (§2.12) also gets each answer through `answer_stream()`, with no retry. `answer()` (§2.2), the score and the command line do not change, and the eval, the score and the command line keep 0 retries (RULES.md §7).
- **`answer_stream(question, asker_region=None, version="fixed", retry=None)`:** the same input check as `answer()` (`AnswerInputError` at once, before the first event and before any build), the same `build(version)`, retrieval and request as `answer()`. It returns an iterator of events:
  1. `{"type": "sources", "sources": [...]}` after the retrieval: the `sources` of §2.2.
  2. `{"type": "text", "text": <piece>}` for each new piece of the answer text, in order. The baseline gives the text pieces of the reply. The grounded prompts (§2.34 to §2.36) give the new text of the JSON key `answer` (`AnswerText`). The pieces of the thinking are not sent.
  3. `{"type": "result", "result": <the 7 keys of §2.2>}`: the result of `answer()` for the same reply. `latency_ms` is the time from after the input check to this event. The joined text pieces are the `answer` before the white space at the start and the end is removed.
- **Request:** `stream` of `BaselineGenerator` and `GroundedGenerator` sends the arguments of `generate` (`BaselineGenerator.arguments`) plus `stream=True` (T-stream-02). From the raw events of the SDK it reads `message_start` (input tokens), `content_block_delta` with `text_delta` (the text), and `message_delta` (the stop reason and the output tokens). At the end it writes one call log line (§2.7) and does the checks of `generate`: a stop that is not `end_turn`, and each reply error of §2.34, raise the same `GenerateError` after the log line. The SDK stream is a context manager, so it is closed after an error and at the end. When the client stops reading, Starlette stops the iteration, but the stream is closed only when Python collects the generator.
- **`AnswerText`:** the text of the JSON string `answer` before the full reply is there. It finds `"answer":"`, decodes the escapes that are complete, keeps back an escape that is not complete (`\` or `\u` with fewer than 4 digits) and the first half of a surrogate pair, and stops at the closing quote. A wrong escape raises `GenerateError` (`generate: the streamed reply has a wrong escape (…)`). It does not check the rest of the reply: `GroundedGenerator.reply` checks the full reply at the end.
- **Retries** (RULES.md §7, exception for the app, owner, 2026-12-06; D-new-app-08): `Retry.load()` reads `config/app.yaml` (§5.6) and logs each parameter. `build(version, retry)` wraps the OpenAI client of the embedder and the Anthropic client of the generator (and so of the reranker) with `retry.wrap`. Each `messages.create` and `embeddings.create` then goes through `Retry.call`:
  - retried: a connection error (`APIConnectionError` that is not a timeout), HTTP 429 and HTTP 5xx (also 529 "overloaded") of the `anthropic` and `openai` SDKs;
  - not retried: a timeout (`APITimeoutError`, after `api_timeout_seconds`; owner: a retry after 120 s makes the wait too long), each other HTTP status, and each error that is not an SDK error;
  - the wait is `app_retry_wait_seconds` before the first retry and doubles after each retry (1 s, then 2 s); the `retry-after` header is not used;
  - each retry writes one WARNING line (logger `ragdemo.retry`): `retry: <sdk> <resource>: try <n> of <m> failed (<error class>: <cause>); next try in <s> s`;
  - after `app_max_retries` retries, the error of the last try goes to the caller with no change.
  A streamed request is retried only until the SDK returns the stream (the HTTP status of the reply). An error in the middle of a stream is not retried: the text was already sent.
- **HTTP:** `POST /ask/stream` (§2.25) calls the stream function and gets the first event before the response starts, so an input error gives HTTP 422 and a settings, index, embedding or SDK error before the first event gives HTTP 502, as `/ask`. Then each event is one JSON line (`application/x-ndjson`, UTF-8, `ensure_ascii=False`). The `result` event is checked with `check_result` before it is sent. An error after the first event cannot change the status (200): the app logs it with its traceback (logger `ragdemo.app`) and sends `{"type": "error", "detail": <text>}` as the last line; the text is `<module>: <cause>`, or `<sdk>: <error class>: <cause>` for an SDK error (D-new-app-05), or `app: <error class>: <cause>` for each other error.
- **Errors:** those of §2.2 and §2.34, at the same steps. A failed stream has no partial result: the page shows the error.
- **Limits:**
  - The answer model thinks before it writes (`answer_effort: medium`, about 80% of the output tokens, `eval/ablation.md` §2.5), and the thinking is not sent. So the sources show after the retrieval (about 0.3 s with a new question), but the first words of the answer show only after the thinking. T-stream-06 measures both times; `docs/production.md` gives them. Result 2026-12-06: sources 27 ms, first text 4,511 ms, result 4,860 ms (one GB question, `fixed`).
  - An error in the middle of a stream adds no line to the call log: the SDK gives the output tokens only at the end, so a stopped answer call can cost money that `make costs` does not show.
  - A retried call that failed costs no tokens for an HTTP 429 or 5xx reply [unknown for a connection error that stopped after the request was sent].
  - `config/app.yaml` is in `config/`, so the input check of §2.2 accepts the version name `app`, and `load("app")` then stops with a `SettingsError` (the same as `eval`, `ingest`, `prices` and `questions`).

### 2.38 Answers with no thinking and the grounded answer v4, fix9 (`src/ragdemo/generate/`, `src/ragdemo/settings.py`, `prompts/grounded-v4.txt`, `config/fix9a.yaml`, `config/fix9b.yaml`)
Card RAG 12.5. D-new-fixedv2-01, D-new-fixedv2-07 items A and B, D-new-fixedv2-08. fix9a and fix9b start from `fixed` (`fix8` = `fixed`, D-new-fixedv2-06).
- **Thinking setting:** the version key `answer_thinking` (§5): `null` (default), `disabled` or `between_tools`. With a value, `BaselineGenerator.arguments` adds `thinking: {"type": <value>}` to the request, so `generate` and `stream` (§2.37) send it, and each generator that is made from `BaselineGenerator` sends it. With `null`, the request has no `thinking` field: the requests of `baseline`, `fixed` and the fix versions before fix9 do not change.
- **Provider rules** [verified, platform.claude.com/docs/en/build-with-claude/thinking, 2026-12-07; `docs/research/no-thinking.md`]: Claude Haiku 5.5 accepts `disabled` at effort `high` or lower, and returns HTTP 400 for `between_tools`. Claude Sonnet 5.5 accepts `between_tools` (no thinking before the reply) at effort `high` or lower, and returns HTTP 400 for `disabled`. The settings check only the effort rule (a value needs `answer_effort` `low`, `medium` or `high`); a wrong pair of model and value stops at the first call with the HTTP 400 error of the SDK (no fallback, RULES.md §7). T-fix9-06 sends the two real requests.
- **Selection of the reply:** `prompt: grounded-v4` (§5.5); `pipeline.GENERATORS` gives `GroundedV4Generator`.
- **Class:** `GroundedV4Generator` is `GroundedGenerator` (§2.34) with the prompt file `prompts/grounded-v4.txt`, the JSON schema `{"answer": string}` (required, no other key) and its own reply parser. Markers, citations, the result of `answer()` and the stream text (`AnswerText`, §2.37) are those of §2.34 and §2.37.
- **Prompt:** each line of `prompts/grounded-v3.txt` (§2.36), except the two `refused` rules, which one rule replaces at the same place: when the sources do not contain the answer, give exactly the refusal sentence with no other text.
- **Reply:** a JSON object with exactly one key, `answer`, a text that is not empty (white space at the start and the end removed). The reply is a refusal when the text is exactly `REFUSAL_TEXT`; then `refused` is true and `cited` is `[]` (§2.2). A text that has the refusal sentence and other words, or a refusal in other words, is a normal answer with `refused` false; the judge gives its refusal label (D-new-eval-04). So the stop of fix6 (`refused` true with other text, `eval/ablation.md` §2.7) cannot happen.
- **Errors** (`GenerateError`, after the call log line): `generate: the reply is not the JSON answer (<error class>)` (no JSON, not an object, no `answer`); `generate: the reply needs exactly one key, a text 'answer'` (another key, for example `refused`, or an `answer` that is not a text); `generate: the answer has no text`; `generate: the answer cites source <n>, but there are <count> sources`; the stop reason of §2.34.
- **Limits:** fix9a and fix9b change the thinking and the reply format together, so their ablation row cannot separate the two (D-new-fixedv2-07 weak points). With no thinking, `answer_max_tokens` 4096 is far above the visible answer (about 240 tokens, `eval/ablation.md` §2.10).

### 2.39 The app builds each version one time (`src/ragdemo/app.py`, `src/ragdemo/pipeline.py`, `config/app.yaml`)
Card RAG 12.3. D-new-fixedv2-01 item 4, D-new-fixedv2-07 item D, D-new-app-10. L-app-04 (2026-12-06): the sources of a new question came after 2.7 s. Before this card, the app built the pipeline (the index, the keyword index and the API clients) again for each request. The build takes 9 to 14 ms [run, `logs/commands/240-close.txt`, 2026-12-08], so most of the 2.7 s came from the new API clients: each request opened a new connection for the embedding call [unknown: the time of each part].
- **Versions** (card RAG 12.10, D-new-app-12): `baseline`, `fixed` and `fixed-v2`. Each loaded version needs its index (`make chunk`, for `fixed-v2` also `make context`, then `make index`). `fixed-v2` uses the same chunks and the same vectors as `fixed` (`context_use: keyword`, §2.40), plus its search lines for the keyword index.
- **Start:** `app.create()` with no stream function reads `AppConfig.load()` (§5.6) and calls `LoadedVersions.build(app_versions, Retry.load())`. It writes the INFO line `app: app_versions=<list>`. Then it calls `pipeline.build(version, retry)` one time for each version, in order. After each build it writes the INFO line `app: version <version> loaded in <ms> ms`. An error of a build (a missing index, a missing API key, a wrong config) stops the start of the app with that error (RULES.md §7).
- **Request:** `POST /ask/stream` calls `LoadedVersions(question, asker_region, version)`:
  1. `check_answer_inputs` (§2.2). A wrong input gives HTTP 422 with its text.
  2. A version that is not in `app_versions` gives `AnswerInputError` `app: version '<version>' is not loaded (config/app.yaml app_versions: <versions>)`, HTTP 422. The app does not build it (no silent fallback, RULES.md §7).
  3. `pipeline.stream_built(pipeline, question, asker_region)` gives the events of §2.37 from the loaded pipeline.
- **`stream_built`:** the events of `answer_stream()` from a built pipeline. `latency_ms` starts when the first event is requested, so it has no build time. `answer_stream()` (the eval runner) does not change: it builds the pipeline for each call, and its `latency_ms` includes the build (T-app-04).
- **Shared objects:** the request threads of the app share one pipeline for each version. The SDK clients keep an idle connection for 5 s (`keepalive_expiry` 5.0, the default of both SDKs) [run, `openai._constants` and `anthropic._constants` of the locked versions, 2026-12-09]. The vector index is read only. The call log appends one line for each call. Two locks prevent errors between threads: the keyword index (§2.32, T-fix3a-10) and the cache write of the embedder (`Embedder.WRITE_LOCK`, §2.13). The second lock is necessary because `baseline`, `fixed` and `fixed-v2` use the same embedding model: side by side, the two columns write the cache file of the same new question at the same time, with the same temporary name (T-app-06).
- **`POST /ask`:** no change. It calls `answer()` (§2.2), which builds the pipeline for each request, with no retry. The page does not use it.
- **Errors:** those of `build` (§2.16) at the start; those of §2.37 for each request.
- **Log:** `create()` with no stream function calls `logging.basicConfig(level=INFO)`, because uvicorn sets up only its own loggers; so the parameters (§5.6) and the load lines are in the output of `make app`.
- **Limits:** the index is loaded only at the start: after `make index VERSION=...` the app must start again. After the start or an idle period, the first request took 1.9 to 2.4 s before the sources and the second 0.6 to 1.0 s; the next new questions took 0.2 to 0.4 s (L-app-05). Card RAG 12.9 measured the parts [run, `logs/commands/arman-46-03-first-request.txt`, `logs/calls.jsonl`, contributor's laptop, Windows, 2026-12-09]: the time is in the OpenAI embedding call (2,184 ms of 2,433 ms; then 601 ms on the open connection of the second request). A test with one free `models.retrieve` request of each client at the start (1.3 to 1.7 s) did not show a gain: the first question came 0 to 26 minutes later (the start log has no time), after the 5-s keep-alive, so the test does not show whether such a request helps within 5 s. The second request of each run used an open connection and was also slow (601 and 1,022 ms), so a part of the time is in the embedding service, not in the connection. The code of the test was removed. A request at a fixed interval while the app is idle could keep the service warm [unknown: not tested; it is a paid embedding request or a free request that may not warm the embedding path]. The owner decides whether to accept the limit (card RAG 12.9). Each loaded version uses memory for its index (437 chunks for `fixed`). One process. The locks let one keyword search and one cache write run at a time [unknown: the time of a keyword search on a large index].

### 2.40 Search lines for the keyword search, fix10 (`src/ragdemo/index/context.py`, `prompts/context.txt`, `data/context/`, `config/fix10.yaml`, `config/fixed-v2.yaml`)
Card RAG 12.8. D-new-fixedv2-07 item E, D-new-fixedv2-10. Target: the vocabulary misses of the retrieval (`d-single-07`: "next shift" against "Daily rest - a break between working days").
- **Line writer:** `make context VERSION=<version>` (`python -m ragdemo.index.context VERSION`) reads `data/index/<version>/chunks.jsonl` (§2.11). For each chunk that has no line, it sends one request to `context_model` (§5): the system paragraph of `prompts/context.txt`, and its template with `{page}` (the texts of the chunks of the same page, in order, with an empty line between) and `{chunk}` (the chunk text), filled in one pass. The request has `max_tokens` = `context_max_tokens`, `thinking: {"type": "disabled"}` (Claude Haiku 5.5; another model can reject it with HTTP 400, §2.38), no effort field, no retry. Each call has a call log line with the purpose `context`. The line is the reply text with each run of white space made one space.
- **Line file:** `data/context/<context_model>.jsonl` (committed, D-new-fixedv2-10): one JSON object for each line, `{"chunk_sha256", "prompt_sha256", "line"}`. A line is found by the sha256 of the chunk text and the sha256 of the bytes of `prompts/context.txt`, so a changed chunk or a changed prompt needs a new line. The writer keeps the lines that are in the file, adds the new lines, and writes the file (atomic) after each new line, so a stopped run keeps each line that it paid for. An INFO line every 50 new lines and a summary line at the end give the progress, the tokens and the cost.
- **Search texts:** `SearchLines.of(config)` gives the lines and `context_use` of a config, or `None` with no `context_model`. The search text of a chunk is its text, an empty line and its line. `context_use` selects where: `keyword` (the keyword index, §2.32), `vector` (the vectors, §2.13) or `both`. `HybridRetriever` and `KeywordIndex` take the search texts of the keyword search; `VectorIndex.build` embeds the search texts of the vector search and writes their sha256 in `index.json` (`search_sha256`, only for an index of search texts, so the files of the other versions do not change). The chunks, the answer model and the sources keep the chunk text.
- **Order of the commands:** `make chunk`, `make context` (paid only for chunks with no line; a fresh clone has all the lines of `fix10` and `fixed-v2`), `make index`.
- **Errors:** `ContextError`: a version with no `context_model`; no chunks file; a prompt file with no system paragraph or with no `{page}` or `{chunk}`; a line file line that is not a record (with its line number); a chunks file line that is not a chunk (with its line number); a chunk with no line (`context: <file> has no search line for <chunk id> with prompts/context.txt: run make context with the version of this config`); a stop that is not `end_turn` or a reply with no text (after the call log line). `EmbedError`: an index of other search texts than those of the config. The command line (§2.16) and the app (§2.39) report a `ContextError` of `build` with its text, as the other errors of the pipeline. `KeywordError`: a count of search texts that is not the count of chunks. The settings refuse a config where the 3 `context_` keys are not all set or all null, and `context_use` `keyword` or `both` with no keyword search (`fusion_k`).
- **Selection:** the offline sweep `logs/commands/242-sweep.py` selected `context_use: keyword` (`eval/ablation.md` §2.12): with `vector`, `d-trap-08` lost a gold section.
- **Limits:** the lines are model text, written once (USD 0.17 for 437 chunks with Claude Haiku 5.5); the prompt asks for questions that the chunk answers, but a line can name a case that the chunk does not cover. Only the retrieval reads a line, never the answer model. The writer sends one request at a time (about 10 minutes for 437 chunks).

### 2.41 The public showcase (`src/ragdemo/showcase.py`, `showcase/`)
PLAN.md R-19, D-new-showcase-01 (session 20). Company decision 0051 option 2: the video and a public showcase repository, with no source code.
- **Command:** `make showcase OUT=<folder> [VIDEO=<link>]` (`python -m ragdemo.showcase <folder> [<link>]`). No API call. Exit code 2 with the usage for a wrong argument count; exit code 1 with the `ShowcaseError` message.
- **Inputs:** `showcase/README.md`, `showcase/architecture.md`, `showcase/evaluation.md`, `showcase/ATTRIBUTION.md` (the hand-written text; the README has one `{video}` field), `.editorconfig`, `.gitattributes`, `results/comparison.md`, `results/compare/baseline_vs_fixed-v2_test-v2.md`, `results/compare/baseline_vs_fixed_test-v2.md`, `questions/test.jsonl`, `questions/test-v2.jsonl`, `docs/limits.md`, `eval/judge-check.md`, `eval/ablation.md` (the list `COPIES`), and `results/<version>/<set>/scores.jsonl` and `outputs.jsonl` of `baseline` and `fixed` on `test`, and of `baseline`, `fixed` and `fixed-v2` on `test-v2` (`SETS`).
- **Outputs** (18 files in `<folder>`): each file of `COPIES` at its showcase path (`results/summary-test.md`, `results/summary-test-v2.md`, `results/summary-test-v2-fixed.md`, `docs/…`, `questions/…`); `results/<set>.md`: one row for each question with the label of each version and the pass count of each version; `results/failures-<set>.md`: each failed answer of `fixed` (on `test`) and `fixed-v2` (on `test-v2`) with the question, the gold answer, the full answer and the judge reason; the mark file `.showcase`.
- **Labels:** an unanswerable question passes only with `refused`. An answerable question passes only with `correct`, no `wrong_region` and no `refused`; a failed label names each problem (`wrong, wrong region`; `correct, false refusal`). The pass counts agree with the published numbers: `fixed` 31/40 on `test`, `fixed-v2` 30/40 on `test-v2`.
- **Folder rule:** the folder is created, or it holds only `BASE` (`.git`, `README.md`, `.editorconfig`, `.gitattributes`: a clone of the company template after its `.claude/` and `.github/` are removed), or it holds the mark file of an earlier run. Then each entry except `.git` and the mark file is removed and the files are written. Any other folder stops the command and loses no file.
- **Errors:** `ShowcaseError`: a missing input file; a question with no score of a version; a source in `FORBIDDEN` (`src/`, `prompts/`, `config/`, `tools/`, `tests/`, `data/`, `cache/`, `app/`, `.env`); a README with no `{video}` field; an email address or a telephone number in any output text (checked before the folder changes); a folder that the folder rule refuses.
- **Limits:** the numbers in the hand-written text of `showcase/` are typed; the agent checked each one against the result files (D-new-showcase-03). The tables are generated. The contact check finds email addresses and UK-style telephone numbers only.

## 3. Data formats

**Processed page** (`data/processed/{region}/{slug}.json`):

```json
{"url": "...", "title": "...", "region": "GB", "fetched_at": "2026-11-27T10:00:00Z",
 "licence": "OGL-UK-3.0",
 "sections": [{"heading": "...", "level": 2, "url": "...", "anchor": "...", "text": "..."}]}
```

`url` and `fetched_at` come from the `.meta.json` file. `level` is 1 (a page or guide part), 2 (`h2`, or a division of a calendar page) or 3 (`h3`). The section `url` is the URL of the guide part (D-new-parser-02). The section `anchor` is unique in its section `url`; a gold source is `<section url>#<anchor>` (D-new-parser-11). The rules are in §2.4.

**Corpus manifest** (`data/manifest.csv`, §2.6, D-new-corpus-01):

```
slug,url,region,title,words,fetched_at,raw_sha256,processed_sha256
paternity-pay-leave,https://www.gov.uk/paternity-pay-leave,GB,Paternity pay and leave,1698,2026-11-29T15:09:29Z,<64 hex>,<64 hex>
```

**Chunk:** `{chunk_id, url, text}` in the baseline. The fixed version adds `title, section, region`. Its text starts with a header, for example `[GB] Holiday entitlement › Calculating leave`.

**Question** (one JSON object on each line of `questions/dev.jsonl` and `questions/test.jsonl`):

```json
{"id": "t-trap-03", "set": "test", "kind": "trap", "asker_region": "NI",
 "question": "I work in Belfast. ...", "gold_answer": "...",
 "gold_sources": ["https://www.nidirect.gov.uk/...#<anchor>"],
 "answerable": true, "notes": "GB rule: ..."}
```

`kind` is `single`, `trap`, `multi`, or `unanswerable`. An unanswerable question has `answerable: false`, `gold_answer: "not covered"`, and no gold sources. `id` is `<d|t>-<kind>-NN`: `d` for the development set, `t` for the test set. A gold source is `<section url>#<anchor>` of one section of `corpus-v1` (D-new-parser-11). `notes` of a trap question gives the rule of the other region. All the rules are in §2.8.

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
| fix9a, fix9b | `fixed` + an answer model with no thinking (Haiku 5.5 `disabled`; Sonnet 5.5 `between_tools`) and the reply with no `refused` field (§2.38); candidates for `fixed-v2` (R-18) |
| fix10 | `fix9b` + a search line for each chunk in the keyword search (§2.40) |
| fixed-v2 | The values of `fix10` (D-new-fixedv2-11), frozen at tag `fixed-v2` before its one `test-v2` run (card RAG 12.6) |

## 5. Parameters

Each parameter is in `config/*.yaml`, in this table, and in the startup log.

| Name | Baseline value | Reason |
|---|---|---|
| `chunk_size_tokens` | 1000 | Common default for a first RAG build. |
| `chunk_overlap_tokens` | 100 | Common default for a first RAG build. |
| `chunker` | `fixed` | Card RAG 4.2: fixed token windows. fix1 uses `sections` (§5.5). |
| `chunk_min_tokens` | `null` | Used only by the chunker `sections` (§5.5). |
| `region_filter` | `false` | The baseline does not use the asker region. fix2 filters by it (§5.5). |
| `fusion_candidates` | `null` | No hybrid search. fix3a uses it (§5.5). |
| `fusion_k` | `null` | No hybrid search. fix3a uses it (§5.5). |
| `rerank_model` | `null` | No rerank. fix3b uses it (§5.5). |
| `rerank_candidates` | `null` | No rerank. fix3b uses it (§5.5). |
| `prompt` | `baseline` | `prompts/baseline.txt`: no citation and no refusal instruction (R-16). fix4 uses `grounded`, fix5 uses `grounded-v2` (§5.5). |
| `top_k` | 4 | Common default for a first RAG build. |
| `embedding_model` | `text-embedding-3-small` | D-new-setup-06: low cost, no shutdown announced, common first-build choice. |
| `answer_model` | `claude-haiku-5-5` | D-new-setup-06: pinned snapshot, lowest cost. |
| `answer_effort` | `medium` | D-new-setup-10: provider default; replaces temperature 0. |
| `answer_thinking` | `null` | D-new-fixedv2-08: no `thinking` field in the request (the model default: the thinking is on). `disabled` or `between_tools` turns it off (§2.38); either value needs `answer_effort` `high` or lower. The configs before fix9 do not write the key. |
| `context_model` | `null` | D-new-fixedv2-10: no search lines (§2.40). The configs before fix10 do not write the 3 `context_` keys. |
| `context_use` | `null` | D-new-fixedv2-10: where the search line is used: `keyword`, `vector` or `both` (§2.40). |
| `context_max_tokens` | `null` | D-new-fixedv2-10: the output limit of one line request (§2.40). |
| `answer_max_tokens` | 4096 | D-new-setup-10: thinking counts toward the limit, so leave room. |
| `embedding_batch_size` | 100 | The 82 baseline chunks go in 1 request; below the OpenAI limit of 2,048 inputs for each request. |
| `api_max_retries` | 0 | RULES.md §7 and D-new-libraries-06: no automatic retry of a model API call. The config accepts only 0. |
| `api_timeout_seconds` | 120 | RULES.md §7: no hidden timeout (the SDK default is 600 s). One answer of 4,096 tokens ends well before it. |

### 5.1 Ingest parameters (`config/ingest.yaml`)

| Name | Value | Reason |
|---|---|---|
| `fetch_delay_seconds` | 10 | The nidirect `robots.txt` gives `Crawl-delay: 10`. GOV.UK uses the same delay, because the run time is not important. |
| `fetch_max_attempts` | 3 | Covers a short network or server problem (RULES.md §7 exception, 2026-11-29). |
| `fetch_retry_wait_seconds` | 60 | A longer wait after a 429 or a 5xx gives the server time to recover. |
| `fetch_timeout_seconds` | 30 | The time limit of one request. RULES.md §7 does not permit a hidden timeout. |
| `user_agent` | `region-aware-employment-rag/0.1 (public research demo)` | Gives the project name (card RAG 2.3). No contact details, because the repository is public. |

### 5.2 Price parameters (`config/prices.yaml`)

All prices are USD for 1 million tokens, standard price, no batch, no cache. Checked on 2026-12-02 [verified, developers.openai.com/api/docs/pricing; platform.claude.com/docs/en/about-claude/pricing].

| Name | Value | Reason |
|---|---|---|
| `checked` | 2026-12-02 | The date of the price check (card RAG 4.7). |
| `text-embedding-3-small` input / output | 0.02 / 0 | OpenAI price; an embedding call has no output tokens. |
| `text-embedding-3-small` limit and above-limit prices | null | One price for each input size. |
| `claude-haiku-5-5` input / output | 0.10 / 0.50 | Anthropic price for prompts up to 100,000 tokens. |
| `claude-haiku-5-5` `price_input_limit_tokens` | 100000 | Anthropic: a larger prompt has the higher price for the full call. |
| `claude-haiku-5-5` above-limit input / output | 0.50 / 2.50 | Anthropic price for prompts over 100,000 tokens. |
| `claude-sonnet-5-5` input / output | 2.00 / 10.00 | Anthropic price, checked 2026-12-07 [verified, platform.claude.com/docs/en/about-claude/pricing]. The answer model of fix9b (D-new-fixedv2-07). |
| `claude-sonnet-5-5` limit and above-limit prices | null | The Anthropic page gives no long-context price for this model. |
| `gpt-6-luna` input / output | 0.10 / 0.50 | OpenAI price for prompts up to 272,000 tokens. |
| `gpt-6-luna` `price_input_limit_tokens` | 272000 | OpenAI: a larger prompt has the long-context price. |
| `gpt-6-luna` above-limit input / output | 0.20 / 0.75 | OpenAI long-context price. |
| `gpt-6.1-terra` input / output | 1.00 / 5.00 | OpenAI price for prompts up to 272,000 tokens, checked 2026-12-03. The OpenAI page shows a half-rate table (0.50 / 2.50); the standard price is 2 times that (the same factor gives the `gpt-6-luna` price). Candidate judge of the faithfulness verdicts (D-new-metrics-07). |
| `gpt-6.1-terra` `price_input_limit_tokens` | 272000 | OpenAI: a larger prompt has the long-context price. |
| `gpt-6.1-terra` above-limit input / output | 2.00 / 7.50 | OpenAI long-context price [reported, devtk.ai, 2026-12-03]. |

### 5.3 Question parameters (`config/questions.yaml`)

| Name | Value | Reason |
|---|---|---|
| `spot_check_size` | 10 | Card RAG 3.7: 10 test questions are checked by hand. |
| `spot_check_seed` | 20261202 | Fixed before the sample was seen (the date of the choice), so the sample is not selected by hand. |

### 5.4 Evaluation parameters (`config/eval.yaml`)

The values are the same for each pipeline version, so that the versions are measured in the same way.

| Name | Value | Reason |
|---|---|---|
| `section_hit_min_chars` | 200 | About 2 sentences of a section: a match on one common sentence is less probable. A gold section that is shorter must be in the chunk completely (§2.17). On the dev set, 100, 200 and 400 give the same result (§2.17, Limits). |
| `judge_model` | `gpt-6-luna` | D-new-setup-06: different model family from the answer model, lowest cost. One judge for each version (D-new-metrics-02). |
| `judge_effort` | `medium` | D-new-setup-10: provider default; replaces temperature 0. |
| `judge_max_tokens` | 2048 | D-new-setup-10: a judge label and a short reason fit. A reply that stops at the limit is an error (§2.19). |
| `judge_reason_max_chars` | 300 | The prompts ask for 200 characters or fewer. The margin keeps a small overrun of the model from stopping a run; a longer reason shows a reply that does not follow the prompt. |
| `judge_timeout_seconds` | 120 | RULES.md §7: no hidden timeout (the SDK default is 600 s). The same value as `api_timeout_seconds` (§5). |
| `faithfulness_model` | `gpt-6.1-terra` | D-new-metrics-07: the model of both Ragas calls (statements and verdicts). The owner's blind labels of 20 disputed dev statements agreed with `gpt-6.1-terra` 14 times and with `gpt-6-luna` 9 times. The same for each version. |
| `faithfulness_max_tokens` | 4096 | §2.20: the verdict reply gives a reason for each statement (an answer of 2,000 characters gives about 15 statements), and the reasoning tokens of the model use the same limit. A reply that stops at the limit is an error, so a low value stops the score. |

### 5.5 Fix parameters (`config/fix1.yaml` to `config/fix4.yaml`)

Each fix version has the values of the version before it, plus the changes in this table (cumulative, §2.30). The other values are the baseline values, so that the comparison is fair.

The 8 fix keys of §5 (`chunker` to `prompt`) default to their baseline value ("off") when a config file does not give them. `config/baseline.yaml` does not give them, so it keeps the bytes of its committed runs, and the runner can reuse those runs (§2.12, D-new-fixes-05). Each `config/fix<n>*.yaml` and the frozen `config/fixed.yaml` give every key (T-fix1-12).

| Version | Name | Value | Reason |
|---|---|---|---|
| fix1 | `chunker` | `sections` | Card RAG 7.1: one chunk for each h2 or h3 section, with a header (§2.30). |
| fix1 | `chunk_size_tokens` | 500 | Card RAG 7.1: a section is cut at paragraph borders above about 500 tokens. |
| fix1 | `chunk_overlap_tokens` | 0 | The chunker `sections` cuts at paragraph borders, so it uses no overlap. |
| fix1 | `chunk_min_tokens` | 50 | Card RAG 7.1 "merge tiny ones": about 2 short sentences. A shorter section gives too little text for a good vector. |
| fix2 | `region_filter` | `true` | Card RAG 7.2: retrieval only from the pages of the asker region (§2.31). |
| fix3a | `fusion_candidates` | 20 | Card RAG 7.3: the top 20 of the vector search and the top 20 of the keyword search (§2.32). |
| fix3a | `fusion_k` | 60 | Card RAG 7.3: the constant of reciprocal rank fusion that its paper uses (Cormack, Clarke and Büttcher, SIGIR 2009). |
| fix3b | `rerank_model` | `claude-haiku-5-5` | D-new-libraries-03 (PROPOSED): the answer model as reranker; no new provider or key (§2.33). |
| fix3b | `rerank_candidates` | 20 | Card RAG 7.4: rerank the fused top 20. |
| fix3b-top6 | `top_k` | 6 | Card RAG 7.4: the second variant, for multi-page questions. |
| fix4 | `prompt` | `grounded` | Card RAG 7.5: `prompts/fixed.txt`, numbered sources, a citation for each claim, the exact refusal, the region, a JSON reply (§2.34). |
| fix5 | `prompt` | `grounded-v2` | Card RAG 7.6: fix5 = fix3a + the grounded prompt `grounded-v2` (§2.35), no reranker (D-new-libraries-03, D-new-final-02 and D-new-fixedv1-01, ACCEPTED). The candidate for `config/fixed.yaml`. |
| fix5-top8 | `top_k` | 8 | Card RAG 7.6: the fix1 chunks have a mean of 149 tokens (baseline 742), so the top 4 gives about 600 tokens of source text (baseline about 3,000). 8 chunks give about 1,200 tokens (`eval/ablation.md` §5). |
| fix6 | `answer_effort` | `low` | Card RAG 7.7, D-new-fixedv1-09: less thinking for a lower latency (the answer call is 99.6% of the latency, `eval/ablation.md` §2.5). A model setting, not a RAG fix. Dropped: a reply error in run 1, about 1 s faster (D-new-fixedv1-11, `eval/ablation.md` §2.7). |
| fix7 | `prompt` | `grounded-v3` | Card RAG 7.9, D-new-fixedv1-12: fix5-top8 with the rule for complete answers (§2.36). |
| fixed | all keys | the values of `fix7` | D-new-fixedv1-13: selected by the keep rule of D-new-fixedv1-12 on 3 dev runs of 35 questions (`eval/ablation.md` §2.9). Frozen at tag `fixed-v1` (`1c6ed61`) for card RAG 8.1. |
| fix9a | `prompt` | `grounded-v4` | Card RAG 12.5, D-new-fixedv2-07 item B: the reply has no `refused` field (§2.38). fix9a starts from `fixed` (`fix8` = `fixed`, D-new-fixedv2-06). |
| fix9a | `answer_thinking` | `disabled` | D-new-fixedv2-07 item A: Claude Haiku 5.5 with no thinking (the answer call is 99.6% of the time, about 80% of its output is thinking, `eval/ablation.md` §2.10). `answer_effort` stays `medium`. |
| fix9b | `prompt` | `grounded-v4` | As fix9a. fix9b starts from `fixed`, not from fix9a. |
| fix9b | `answer_model` | `claude-sonnet-5-5` | D-new-fixedv2-01: the larger model, with no thinking before the reply (USD 2 / 10 for 1 million tokens, §5.2). |
| fix9b | `answer_thinking` | `between_tools` | D-new-fixedv2-07 item A: Claude Sonnet 5.5 rejects `disabled`; `between_tools` turns off the thinking before the reply. |
| fix10 | `context_model` | `claude-haiku-5-5` | D-new-fixedv2-10 (owner, 2026-12-08): writes the search lines; USD 0.17 for 437 chunks. fix10 starts from `fix9b` (D-new-fixedv2-09). |
| fix10 | `context_use` | `keyword` | D-new-fixedv2-10: selected by the offline sweep (`eval/ablation.md` §2.12): `d-single-07` found, no loss; `vector` loses `d-trap-08`. |
| fix10 | `context_max_tokens` | 300 | 3 to 5 short questions; the longest line has 119 tokens. A longer reply stops the run (no cut line). |
| fixed-v2 | all keys | the values of `fix10` | D-new-fixedv2-11 (owner, 2026-12-08): selected after the 3+3 dev runs (`eval/ablation.md` §2.12). Frozen at tag `fixed-v2` for card RAG 12.6. |

### 5.6 App parameters (`config/app.yaml`)

Card RAG 9.5 and RAG 12.3. Only the app reads this file (§2.37, §2.39). The versions, the eval and the command line keep `api_max_retries` 0 (§5).

| Name | Value | Reason |
|---|---|---|
| `app_max_retries` | 2 | RULES.md §7 (exception for the app, owner, 2026-12-06): an HTTP 429 or 5xx (529 "overloaded") usually ends within a few seconds; a third failure goes to the page. The config accepts 0 to 5. |
| `app_retry_wait_seconds` | 1.0 | The wait before the first retry; it doubles (1 s, 2 s), so 2 retries add at most 3 s of waiting. The config accepts more than 0 and up to 10. |
| `app_versions` | `[baseline, fixed, fixed-v2]` | Card RAG 12.3 (§2.39): the app builds these versions one time at the start; they are the versions of the ask page (§2.26, T-app-07). `/ask/stream` gives HTTP 422 for each other version. The config needs at least one version. Card RAG 12.10: `fixed-v2` is the fixed version of the demo (D-new-fixedv2-12); `fixed` stays for a comparison (D-new-app-12). |

## 6. Commands (`tools/check.py` and `make` targets)
`install`, `test`, `lint`, `ingest` (fetch, then parse, then manifest), `chunk VERSION=` (§2.11), `context VERSION=` (§2.40), `index VERSION=`, `ask`, `validate-questions SETS= COMPLETE=` (§2.8), `spot-check` (§2.9), `check-frozen` (§2.10), `run VERSION= SET=`, `score VERSION= SET=` (§2.18), `eval VERSION= SET=`, `compare A= B= SET=`, `costs`, `app`.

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
| `corpus-v1` | Processed documents frozen: `data/processed/` and `data/manifest.csv` of the 44 pages of 2026-11-29. The raw pages stay in the private archive (D-new-corpus-02). |
| `test-set-frozen` | Test questions frozen, before any run on the test set |
| `baseline-v1` | Baseline code, before its test run |
| `fixed-v1` | Final configuration, before its test run |
| `fixed-v2` | `config/fixed-v2.yaml` (the values of `fix10`, D-new-fixedv2-11) and its search lines, before its one `test-v2` run (card RAG 12.6) |

The runner (§2.12) refuses a test run when `questions/test.jsonl` does not agree with `eval/frozen.sha256` (`check_frozen`, §2.10) or with the file of the tag `test-set-frozen`, or when the working tree has changes outside `results/`. On `test-v2` it uses `eval/frozen-test-v2.sha256` and the tag `test-v2-frozen` in the same way, and it refuses a version whose `config/<version>.yaml` is not the file of its tag (`baseline-v1`, `fixed-v1`, `fixed-v2`; D-new-testv2-01). The code of `baseline-v1` and `fixed-v1` cannot read `test-v2`, so the three `test-v2` runs use the code of card RAG 12.6 with the config of each tag. It refuses a second complete test run of the same version unless forced, and it logs the forced run as a WARNING.
