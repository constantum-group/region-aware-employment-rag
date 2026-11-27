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
- Status: OPEN. Research comes next (milestone 1).

### D-new-setup-07: Code licence for our own code (MIT or Apache-2.0)
- Status: OPEN. `main` has no `LICENSE` file yet.

## Easy to reverse
- D-new-setup-08: `make` is the command entry point. `check.sh` (from the CI setup) calls the `make` targets.
- D-new-setup-09: Fact labels are [verified], [reported], [run], [unknown], with a source and a date.
