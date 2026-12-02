# ARCHITECTURE

Change this file in the same commit as the code that it describes. Status: the skeleton, the settings loader, the shared helpers, the raw page store, the topic list reader, the page fetcher, the page parser and the corpus manifest writer exist. `corpus-v1` is the frozen corpus (§7). Other modules are planned.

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
│   ├── manifest.csv   slug, url, region, title, words, fetched_at, raw_sha256, processed_sha256 (§2.6, §3)
│   ├── raw/{GB,NI}/   fetched pages and their .meta.json files (git-ignored, D-new-fetcher-01)
│   └── processed/{GB,NI}/   one JSON file for each page (§2.4, §3)
├── questions/         dev.jsonl, test.jsonl, spot-check.md
├── src/ragdemo/
│   ├── files.py       shared file helpers (§2.5)
│   ├── command.py     shared command entry point (§2.5)
│   ├── settings.py    config and secrets loader
│   ├── costs.py       API call log and total spend (§2.7)
│   ├── ingest/        raw and topics (§2.5), fetch (§2.3), parse (§2.4), manifest (§2.6)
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
  - `problems(cause)`: each problem of a pydantic `ValidationError` as `key: message`, on one line. `read_yaml_model` and the call log (§2.7) use it.
  - The caller gives its error class and its context (`<module>: <file or URL>`), so each error message gives the module and the cause (RULES.md §7).
- **`src/ragdemo/command.py`:** `run_command(arguments, usage, run, error, logger)` is the entry point of each command with no arguments (fetcher, parser, manifest writer). An argument prints `usage` on stderr and gives exit code 2 before `run` starts. An `error` from `run` is logged and gives exit code 1. A different error is not caught. Otherwise exit code 0.
- **`src/ragdemo/ingest/topics.py` (topic list):** `TOPICS_CSV` is `data/topics.csv`. `load_topics(path, context, error)` gives each row as a `Topic` (name, and the URLs of each region split at `;`, D-new-topics-01), in file order. A missing file or a missing `topic`, `gb_urls` or `ni_urls` column raises `error("<context>: <cause>")`. The caller checks the URLs. The fetcher (§2.3) and the manifest writer (§2.6) use it.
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
| `gpt-6-luna` input / output | 0.10 / 0.50 | OpenAI price for prompts up to 272,000 tokens. |
| `gpt-6-luna` `price_input_limit_tokens` | 272000 | OpenAI: a larger prompt has the long-context price. |
| `gpt-6-luna` above-limit input / output | 0.20 / 0.75 | OpenAI long-context price. |

## 6. Commands (`tools/check.py` and `make` targets)
`install`, `test`, `lint`, `ingest` (fetch, then parse, then manifest), `chunk VERSION=`, `index VERSION=`, `ask`, `validate-questions`, `run VERSION= SET=`, `eval VERSION= SET=`, `compare A= B= SET=`, `costs`, `app`.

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

The runner refuses a test run when `questions/test.jsonl` does not agree with `eval/frozen.sha256`. It refuses a second test run of the same version unless forced, and it logs the forced run.
