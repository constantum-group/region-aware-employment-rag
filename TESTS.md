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

Approved: 2026-11-27 (T-ci-01, T-ci-02, T-ci-03 for `check.sh`, L-ci-01, L-ci-02). Approved: 2026-11-28 (owner; T-ci-01 to T-ci-03 changed for `tools/check.py`, T-ci-04, T-ci-05, L-ci-01 changed, L-ci-03).

## Live checklist

| ID | Requirement | Step | Expected result | Last result |
|---|---|---|---|---|
| L-setup-01 | Skeleton runs on a fresh clone | Clone the repository into a new folder; run `make install && make test` | Both commands pass | pass, 2026-11-27 (owner, branch `chore/project-setup` at `ebff79f`) |
| L-setup-02 | The API keys have a spending cap | Open the OpenAI project `rag-demo` and the Anthropic workspace `rag-demo` | Each shows a monthly limit of USD 10; the Anthropic workspace is not the default | pass, 2026-11-27 (owner report; workspace `rag-demo`; the loader finds both keys) |
| L-ci-01 | Each pull request runs lint and unit tests, with no API call | Open a pull request from `ci/uv-only-check` (after the `claude-files` change that installs uv, `claude-files` #8, is on its `main`) | The `check` workflow is green; its log shows the step "uv for Python projects" and `check.py unit: exit code 0` | pass, 2026-11-28 (owner, pull request #3 at `81651dd`); CI green again at `84efc73`, 2 of 2 checks (contributor report, 2026-11-28) |
| L-ci-02 | The secret scan stops a key before it goes into git | On a local throwaway branch, `uv run pre-commit install`, add a file with a clearly fake test key, `git commit`. Do not push. Delete the branch. | The `gitleaks` hook fails and the commit is not made | pass, 2026-11-27 (contributor, branch `test/fake-key` from `82fe89c`; `aws-access-token`, "leaks found: 1"; branch deleted at `82fe89c`, so no commit was made) |
| L-ci-03 | The company build-check hook passes on a Windows laptop (D-new-ci-08) | On Windows, with uv 0.13.9 or newer: in `cmd.exe`, in the project folder, run `uv run --locked python tools/check.py unit`. Then let Claude Code end one turn after a small change in the project. | The command exits with code 0 and writes `test-results/unit-<UTC time>.txt`; the hook shows no "build check is still failing" message | pass, 2026-11-28 (contributor, Windows 11, uv 0.13.9, branch at `81651dd`; `cmd.exe`: ruff check pass, ruff format pass, 30 of 30 unit tests, exit code 0, `unit-20261128T140412Z.txt`; hook: no failure message) |
