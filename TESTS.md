# TESTS

Each test comes from a requirement (`PLAN.md`) or a module contract (`ARCHITECTURE.md`), not from the code. The test docstring gives the test ID and the requirement.

Levels:
- **unit:** no model, no API call. Runs in CI.
- **model:** real API calls, recorded data.
- **sim:** the full program with simulated inputs.
- **live:** manual checklist in this file. When a live test can be simulated, write a sim test.

Run: `uv run --locked python tools/check.py [unit|model|sim|all]`. Results go to `test-results/`.

ID format: `T-<module>-NN`, for example `T-settings-01`.

## Test entries

The contributor approves each test list before Claude writes the entries. Approved: 2026-11-27 (T-skeleton-01, T-settings-01 to 11, L-setup-01, L-setup-02).

| ID | Requirement | Input | Expected result | Level |
|---|---|---|---|---|
| T-skeleton-01 | Skeleton: the package installs and imports | `import ragdemo` after `make install` | `ragdemo.__version__` equals the version in `pyproject.toml` | unit |
| T-settings-01 | ARCHITECTURE §5 parameter table | `load("baseline")` with fake keys | The config values equal the table | unit |
| T-settings-02 | The version is a config flag | `baseline.yaml` (`top_k` 4) and `fixed.yaml` (`top_k` 6) in a temporary folder | Each load reads its own file; `top_k` is 4 and 6 | unit |
| T-settings-03 | Settings contract: unknown version | `load("fix9")` | `SettingsError` that names `fix9` | unit |
| T-settings-04 | Settings contract: missing key | Config without `top_k` | `SettingsError` that names `top_k` | unit |
| T-settings-05 | Settings contract: unknown key | Config with `temperature: 0` | `SettingsError` that names `temperature` | unit |
| T-settings-06 | Settings contract: wrong type or range | `top_k` 0; `chunk_size_tokens` "1000"; overlap 1000; `answer_effort` "none"; `judge_max_tokens` -1 | `SettingsError` that names the key, for each input | unit |
| T-settings-07 | Settings contract: API key not set | Each of `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` removed | `SettingsError` that names the variable | unit |
| T-settings-08 | Startup log; no secrets in logs | `load("baseline")` with fake keys | The log has each `name=value`; no key in the log or in `repr` | unit |
| T-settings-10 | Settings contract: file not readable as a mapping | `baseline.yaml` with invalid YAML; with a list | `SettingsError` that names `baseline.yaml`, for each input | unit |
| T-settings-11 | Settings contract: the shell value wins | `OPENAI_API_KEY` in the shell and a different value in `.env` | The settings hold the shell value | unit |
| T-settings-09 | `.env.example` documents the environment | `.env.example` | Its variables equal `OPENAI_API_KEY` and `ANTHROPIC_API_KEY`, with empty values | unit |
| T-ci-01 | `check.py` contract: wrong argument (ARCHITECTURE §6.1) | `check.py` with no argument; `wrong`; `unit model` | Exit code 2; the usage message on stderr; no step runs; no `test-results/` folder | unit |
| T-ci-02 | `check.py` contract: steps and result file | `check.py unit`, `model`, `sim`, `all` with a fake runner and a fixed UTC time | Exit code 0; the commands are ruff check, ruff format `--check`, then pytest with the marker expression of the level (no `-m` for `all`); one file `test-results/<level>-<UTC time>.txt` that holds each step and ends with the exit code line | unit |
| T-ci-03 | `check.py` contract: failure exit code | `check.py unit` with a fake runner that fails with code 7 for ruff check; for ruff format; for pytest | Exit code 7; no step runs after the failed step; the result file gives exit code 7, for each input | unit |
| T-ci-04 | D-new-ci-08: one check command for bash, sh and `cmd.exe` | `.claude/claude-files.json` | `check` is `uv run --locked python tools/check.py unit`, with no `export`, `&&`, `\|\|`, `\|`, `;`, `$`, `%`, `make`, `bash` or `pipx` | unit |
| T-ci-05 | D-new-ci-08: the uv version that can read `uv.lock` | `pyproject.toml` | `[tool.uv] required-version` is `>=0.13.9` | unit |
| T-topics-01 | Each topic has one or more URLs for each region; D-new-topics-01, D-new-topics-03 | `data/topics.csv` | Columns `topic`, `gb_urls`, `ni_urls`, `difference`; 12 to 20 topics (D-new-topics-03); no duplicate topic; each topic lowercase; one or more URLs per region; each GB URL starts with `https://www.gov.uk/`, each NI URL with `https://www.nidirect.gov.uk/` | unit |
| T-topics-02 | Each topic has a `difference` value; D-new-topics-02 | `data/topics.csv` | Each `difference` value is `same`, or starts with `NI: ` and holds `; GB: ` | unit |
| T-fetch-01 | ARCHITECTURE §5.1 parameter table | `config/ingest.yaml` | It loads; the values equal the table | unit |
| T-fetch-02 | Fetcher contract: config errors | Config with `fetch_max_attempts` missing; an unknown key `retries`; `fetch_timeout_seconds` "30"; `fetch_max_attempts` 0; an empty `user_agent` | `FetchError` `fetch: ingest.yaml: …` that names the key, for each input | unit |
| T-fetch-03 | Fetcher contract: URL rules; D-new-fetcher-04 | A GB URL not on `www.gov.uk`; an NI URL not under `/articles/`; a URL with a query; a slug with capitals and `_`; two GB URLs with the same slug | `FetchError` with the cause, for each input; no request | unit |
| T-fetch-04 | Fetcher contract: a URL in more than one topic is fetched one time | Two topics with the same GB and NI URLs | 2 pages saved; 2 requests | unit |
| T-fetch-05 | Fetcher contract: URL rules on the real topic list | `data/topics.csv` | Each URL passes the URL rules; GB and NI pages; no duplicate URL; no network | unit |
| T-fetch-06 | Fetcher contract: GB page from the Content API | A fake Content API answer for `paternity-pay-leave`, with `details.parts`; with `details.body` | The request goes to `/api/content/…` with the `user_agent` and timeout 30; `<slug>.json` holds the response bytes; `<slug>.meta.json` holds `url`, `region`, `slug`, `fetched_at`, `attempts`, and `files` with `source_url`, `content_type`, `bytes`, `sha256` | unit |
| T-fetch-07 | Fetcher contract: NI page as HTML | A fake HTML answer | `<slug>.html` holds the response bytes; `files` gives the NI URL; no `.tmp` file stays | unit |
| T-fetch-08 | D-new-fetcher-02: calendar pages | A Content API answer with `schema_name` `calendar`, and a calendar file | Both `bank-holidays.json` and `bank-holidays.calendar.json` are saved and listed in `files`; the log gives `requests=2 retries=0` | unit |
| T-fetch-09 | Card RAG 2.3 "Done when": a second run skips saved pages | Two runs on the same folder | The second run sends no request; the summary gives 2 skipped; the log gives `skipped` | unit |
| T-fetch-10 | Fetcher contract: a saved page that changed or cannot be read | A saved page whose file is deleted; edited; whose `.meta.json` has a different URL; is not valid JSON; has no `files`; has a file entry with no `sha256` | `FetchError` that says to delete `<slug>.*`, for each input | unit |
| T-fetch-11 | Fetcher contract: status and content checks, no retry | GB answer 404; 403; 301 with `Location`; `text/html`; invalid JSON; a JSON list; no `details.body` and no `details.parts` | `FetchError` with the cause (a redirect gives the new URL and `topics.csv`); one request; no GB file | unit |
| T-fetch-12 | Fetcher contract: NI content checks | NI answer with an empty body; with `application/json` | `FetchError` with the cause, for each input | unit |
| T-fetch-13 | Fetcher contract: a failed page leaves no file | A calendar page whose calendar file has no `division` and no `events`; whose calendar file is `text/html` | `FetchError` with the cause; no GB file, for each input | unit |
| T-fetch-14 | RULES.md §7 exception: retry after a temporary problem | A connection problem; 503; 429; 429 with `Retry-After: 60`; each one, then a good answer | The page is saved with `attempts` 2; the log gives `requests=1 retries=1`; the summary gives 1 retry; one WARNING that starts with `fetch: <url>: ` and gives the cause; a sleep of `fetch_retry_wait_seconds`, for each input | unit |
| T-fetch-15 | RULES.md §7 exception: the last try fails | 503 three times; 429 three times; a connection problem three times | `FetchError` "after 3 tries"; exactly 3 requests, for each input | unit |
| T-fetch-16 | Fetcher contract: `Retry-After` | 429 with `Retry-After: 120`; with an HTTP date | `FetchError` with the cause; one request, for each input | unit |
| T-fetch-17 | Fetcher contract: delay between requests | Two pages, a fake clock | The second request starts 10 or more seconds after the first | unit |
| T-fetch-18 | Fetcher contract: startup log and summary (RULES.md §7) | One run | The log has each parameter as `fetch: name=value` and `fetch: done: 2 saved, 0 skipped, 0 retries` | unit |
| T-fetch-19 | Fetcher contract: wrong argument | `main(["--all"])` | Exit code 2; the usage message on stderr; no request | unit |
| T-fetch-20 | Fetcher contract: error exit code | A run with a 404 answer | Exit code 1; the log gives `fetch: <url>: HTTP 404` | unit |
| T-fetch-21 | D-new-fetcher-05: `urllib_get` sends the User-Agent and does not follow a redirect | A local HTTP server on `127.0.0.1` with `/page` (200), `/moved` (301), `/down` (503) | Status 200 with the body and the media type; 301 with its `Location` and no second request; 503 | unit |
| T-fetch-22 | Fetcher contract: a connection problem | A response on `127.0.0.1` that closes before its full `Content-Length`; a closed port on `127.0.0.1` | `ConnectionProblem` "no response", for each input | unit |
| T-fetch-23 | Fetcher contract: the topics file | No `topics.csv`; a `topics.csv` with no `ni_urls` column | `FetchError` `fetch: topics.csv: …` with the cause; no request, for each input | unit |
| T-fetch-24 | Fetcher contract: an old `.tmp` file is written over | `paternity-leave.html.tmp` from a stopped run, then a run | `paternity-leave.html` holds the new response; no `.tmp` file stays | unit |

Approved: 2026-11-27 (T-ci-01, T-ci-02, T-ci-03 for `check.sh`, L-ci-01, L-ci-02). Approved: 2026-11-28 (owner; T-ci-01 to T-ci-03 changed for `tools/check.py`, T-ci-04, T-ci-05, L-ci-01 changed, L-ci-03).

## Live checklist

| ID | Requirement | Step | Expected result | Last result |
|---|---|---|---|---|
| L-setup-01 | Skeleton runs on a fresh clone | Clone the repository into a new folder; run `make install && make test` | Both commands pass | pass, 2026-11-27 (owner, branch `chore/project-setup` at `ebff79f`) |
| L-setup-02 | The API keys have a spending cap | Open the OpenAI project `rag-demo` and the Anthropic workspace `rag-demo` | Each shows a monthly limit of USD 10; the Anthropic workspace is not the default | pass, 2026-11-27 (owner report; workspace `rag-demo`; the loader finds both keys) |
| L-ci-01 | Each pull request runs lint and unit tests, with no API call | Open a pull request from `ci/uv-only-check` (after the `claude-files` change that installs uv, `claude-files` #8, is on its `main`) | The `check` workflow is green; its log shows the step "uv for Python projects" and `check.py unit: exit code 0` | pass, 2026-11-28 (owner, pull request #3 at `81651dd`); CI green again at `84efc73`, 2 of 2 checks (contributor report, 2026-11-28) |
| L-ci-02 | The secret scan stops a key before it goes into git | On a local throwaway branch, `uv run pre-commit install`, add a file with a clearly fake test key, `git commit`. Do not push. Delete the branch. | The `gitleaks` hook fails and the commit is not made | pass, 2026-11-27 (contributor, branch `test/fake-key` from `82fe89c`; `aws-access-token`, "leaks found: 1"; branch deleted at `82fe89c`, so no commit was made) |
| L-ci-03 | The company build-check hook passes on a Windows laptop (D-new-ci-08) | On Windows, with uv 0.13.9 or newer: in `cmd.exe`, in the project folder, run `uv run --locked python tools/check.py unit`. Then let Claude Code end one turn after a small change in the project. | The command exits with code 0 and writes `test-results/unit-<UTC time>.txt`; the hook shows no "build check is still failing" message | pass, 2026-11-28 (contributor, Windows 11, uv 0.13.9, branch at `81651dd`; `cmd.exe`: ruff check pass, ruff format pass, 30 of 30 unit tests, exit code 0, `unit-20261128T140412Z.txt`; hook: no failure message) |
| L-fetch-01 | Card RAG 2.3 "Done when": each URL is saved, and a second run skips the saved pages | In the project folder, on `feat/page-fetcher`: run `uv run --locked python -m ragdemo.ingest.fetch` two times, each with its output to `logs/commands/` with `tee` | Run 1: exit code 0; `fetch: done: 44 saved, 0 skipped`; `data/raw/GB/bank-holidays.calendar.json` exists. Run 2: exit code 0; `fetch: done: 0 saved, 44 skipped, 0 retries` | pass, 2026-11-29 (owner, branch `feat/page-fetcher` at `e1f2c41`). Runs 1, 3 and 5 saved 14, 21 and 9 pages: 44 pages, 45 requests, 0 retries. Two nidirect redirects stopped runs 1 and 3 (D-new-fetcher-08, D-new-fetcher-09). Run 6: `0 saved, 44 skipped, 0 retries`. Logs: `logs/commands/25` to `33`. |
