# DECISIONS

Two levels. *Hard to reverse:* options, weak points, a test that can show the choice is wrong, the owner's reason, status, date. *Easy to reverse:* one line. Do not delete entries. A new fact opens a decision again with a new entry.

IDs: "D-NNN" on `main`. "D-new-<feature>-NN" on a branch. The owner gives the final number at the merge.

## Starting points (from the project brief, 2026-11-26)

| ID | Decision | Status |
|---|---|---|
| D-new-setup-01 | Corpus: GOV.UK (GB) and nidirect (NI) employment guidance, Open Government Licence v3.0. | ACCEPTED 2026-11-26 |
| D-new-setup-02 | Models: embeddings, answers, and judging through an external API only. No local language model. | ACCEPTED 2026-11-26 |
| D-new-setup-03 | No public live endpoint. The public output is the repository, the README, and a video. | ACCEPTED 2026-11-26 |

## Hard to reverse

### D-new-setup-04: Python package manager — uv
- Status: ACCEPTED 2026-11-27 (owner choice in the setup chat).
- Options: uv (`uv.lock`); pip + pip-tools (`requirements.txt`); Poetry (`poetry.lock`).
- Weak points of uv: a younger tool than pip; each contributor and CI must install it.
- Test that can show it is wrong: `uv sync --locked` fails on a fresh clone on a contributor laptop or in CI.
- Reason (owner): ______

### D-new-setup-05: Process files — split between public and private
- Status: ACCEPTED 2026-11-27 (owner choice in the setup chat).
- Public (this repository): `CLAUDE.md`, `AGENTS.md`, `PLAN.md`, `DECISIONS.md`, `ARCHITECTURE.md`, `TESTS.md`. Roles only, no names.
- Private (company records): `RULES.md`, `CONTRIBUTING.md`, `STATE.md`, handovers. `.gitignore` lists `RULES.md` and `STATE.md`, so that a local copy cannot go into git.
- Options: all public; all private; split.
- Weak point of the split: `CLAUDE.md` imports `RULES.md`, which is not in a fresh clone. An agent without the private copy has only the short rules.
- Test that can show it is wrong: a new contributor's agent starts with no `RULES.md` and does not stop.
- Reason (owner): ______

### D-new-setup-06: API provider and models (embedding, answer, judge)
- Status: ACCEPTED 2026-11-27 (owner, setup chat). Research: `docs/research/api-provider.md`.
- Decision: embeddings `text-embedding-3-small` (OpenAI); answers `claude-haiku-5-5` (Anthropic); judge and Ragas LLM `gpt-6-luna` (OpenAI). One OpenAI project and one non-default Anthropic workspace, each with a hard monthly limit of USD 10. One key for each contributor. No Batch API (the latency metric needs synchronous calls).
- Options: F (Gemini free tier, about USD 1); E (this decision, about USD 2); A (Sonnet 5.5 answers, `gpt-6.1-terra` judge, about USD 22); OpenAI only.
- Weak points: both chat models are the smallest tier of their provider; the docs do not say that `gpt-6-luna` is frozen; two providers mean two keys and two caps.
- Test that can show it is wrong: the judge agrees with the owner's labels on fewer than 8 of 10 dev answers. Then the judge moves to `gpt-6.1-terra`.
- Reason (owner): the cheapest option that keeps a pinned answer model, a judge from a different model family, and a hard cap on each key.

### D-new-setup-10: Fixed effort values instead of temperature 0
- Status: ACCEPTED 2026-11-27 (owner, setup chat).
- Fact: Claude Haiku 5.5 docs say "Omit `temperature`, `top_p`, and `top_k`" [verified, platform.claude.com, 2026-11-27]. No candidate documents a deterministic mode.
- Decision: no `temperature` key. Each config has fixed `answer_effort` and `judge_effort` (`medium`, the provider default) and fixed `answer_max_tokens` (4096) and `judge_max_tokens` (2048). An answer that stops at the token limit is an error, not a result. The baseline runs 3 times on the dev set; the report gives the spread.
- Options: (a) this decision; (b) temperature only where a model accepts it, with no noise measurement.
- Weak point: answers can change between runs, so one run per version on the test set has noise.
- Test that can show it is wrong: the spread of the 3 dev runs is 2 or more of 15 questions. Then each version needs more runs.

### D-new-setup-07: Code licence for our own code (MIT or Apache-2.0)
- Status: OPEN. `main` has no `LICENSE` file yet.

## Easy to reverse
- D-new-setup-08: `make` is the command entry point. `check.sh` (from the CI setup) calls the `make` targets.
- D-new-setup-09: Fact labels are [verified], [reported], [run], [unknown], with a source and a date.
- D-new-setup-11: Settings libraries: pydantic 2 (MIT), PyYAML (MIT), python-dotenv (BSD-3-Clause). Build backend: uv_build (MIT OR Apache-2.0). Dev tools: pytest (MIT), ruff (MIT). Versions pinned in `pyproject.toml`; licences checked on PyPI, 2026-11-27.
- D-new-setup-12: `config/fixed.yaml` starts with the baseline values. Milestone 7 changes them.
- D-new-setup-13: `make` targets of later milestones exist now and stop with "not implemented yet".
