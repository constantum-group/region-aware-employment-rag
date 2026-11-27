# TESTS

Each test comes from a requirement (`PLAN.md`) or a module contract (`ARCHITECTURE.md`), not from the code. The test docstring gives the test ID and the requirement.

Levels:
- **unit:** no model, no API call. Runs in CI.
- **model:** real API calls, recorded data.
- **sim:** the full program with simulated inputs.
- **live:** manual checklist in this file. When a live test can be simulated, write a sim test.

Run: `./check.sh [unit|model|sim|all]` (until it exists: `make lint test`). Results go to `test-results/`.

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
| T-ci-01 | `check.sh` contract: wrong argument | `./check.sh` with no argument; `./check.sh wrong` | Non-zero exit code; the usage message on stderr; no `make` call | unit |
| T-ci-02 | `check.sh` contract: result file | `./check.sh unit` with a stub `make` | Exit code 0; one file `test-results/unit-<UTC time>.txt` that holds the `make lint` call, the `make test` call with the unit marker expression, and the exit code line | unit |
| T-ci-03 | `check.sh` contract: failure exit code | `./check.sh unit` with a stub `make` that fails for `lint`; for `test` | Non-zero exit code, for each input | unit |

Approved: 2026-11-27 (T-ci-01, T-ci-02, T-ci-03, L-ci-01, L-ci-02).

## Live checklist

| ID | Requirement | Step | Expected result | Last result |
|---|---|---|---|---|
| L-setup-01 | Skeleton runs on a fresh clone | Clone the repository into a new folder; run `make install && make test` | Both commands pass | pass, 2026-11-27 (owner, branch `chore/project-setup` at `ebff79f`) |
| L-setup-02 | The API keys have a spending cap | Open the OpenAI project `rag-demo` and the Anthropic workspace `rag-demo` | Each shows a monthly limit of USD 10; the Anthropic workspace is not the default | pass, 2026-11-27 (owner report; workspace `rag-demo`; the loader finds both keys) |
| L-ci-01 | Each pull request runs lint and unit tests, with no API call | Open a pull request from `ci/lint-tests-ci` | The `check` workflow is green; its log shows `check.sh unit: exit code 0` | not run |
| L-ci-02 | The secret scan stops a key before it goes into git | On a local throwaway branch, `uv run pre-commit install`, add a file with a clearly fake test key, `git commit`. Do not push. Delete the branch. | The `gitleaks` hook fails and the commit is not made | pass, 2026-11-27 (contributor, branch `test/fake-key` from `82fe89c`; `aws-access-token`, "leaks found: 1"; branch deleted at `82fe89c`, so no commit was made) |
