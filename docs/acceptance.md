# Acceptance check

Card RAG 10.1. The acceptance criteria are in PLAN.md §5 and in the project brief §9. Each row gives the result, the evidence and the date.

Status: 2026-12-07, on `main` `7eab10a`. Both test runs are done (cards RAG 6.2 and 8.1). Criteria 1, 2, 4 and 5 pass (5 again on `7eab10a`). Criterion 3 passes for the README; the video is not made yet (Product operations board), so its part of criterion 3 is checked when the video is made.

| # | Criterion | Result | Evidence |
| - | --------- | ------ | -------- |
| 1 | The results table comes from one command. | pass | `make eval VERSION=<v> SET=<set>` runs, scores and writes `results/<v>/<set>/table.md` (ARCHITECTURE.md §2.21). The test tables `results/baseline/test/table.md` (`325e8fe`) and `results/fixed/test/table.md` (`1c6ed61`) came from it [run, owner, 2026-12-05 and 2026-12-06]. The before-and-after table `results/comparison.md` came from the one command `make compare A=baseline B=fixed SET=test` (D-new-final-01, T-table-26), with no API call [run, contributor's laptop, 2026-12-07]. |
| 2 | The test set is committed before any tuning. | pass | The tag `test-set-frozen` is the commit `b538b01` (2026-12-02 21:14 +0400) [verified, GitHub tags, 2026-12-05]. It is an ancestor of the baseline pipeline commit `ed4910e` and of the first fix commit `3787ba4` (`git merge-base --is-ancestor`) [run, 2026-12-05]. The commits before `b538b01` that change `config/`, `prompts/`, `src/ragdemo/index`, `retrieve`, `generate` or `pipeline.py` are only setup and ingest commits (`83cc4ad`, `dce93b8`, `5abddc1`, `a9ea539`, `cbffe99`, `883a07d`); no pipeline existed before the freeze (`git log b538b01 -- <these paths>`) [run, 2026-12-05]. `questions/test.jsonl` and `eval/frozen.sha256` have no change after `b538b01` (`git diff b538b01 HEAD`), and `make check-frozen` passes [run, 2026-12-05; again on `12e0648`, 2026-12-07]. `b538b01` is an ancestor of the `fixed` test run commit `1c6ed61` [run, 2026-12-07]. |
| 3 | Each number in the README and in the video agrees with `results/comparison.md`. | pass for the README; not run for the video | The README gives test results only in its "Results" section. Each number of that section was searched in `results/comparison.md`, and each one is in it [run, contributor's laptop, 2026-12-07, local log `logs/commands/arman-36-03-readme-numbers.txt`]. The other numbers of the README are not results (question counts, versions, settings). The video is not made yet (Product operations board). |
| 4 | The Open Government Licence attribution statement is present. | pass | The sentence "Contains public sector information licensed under the Open Government Licence v3.0." is in `README.md` (section "Attribution" under "Data"), in `ATTRIBUTION.md` (line 3) and in the app footer (`app/index.html` line 93) [verified, 2026-12-05]. |
| 5 | The repository history has no secrets. | pass | gitleaks 8.21.2 (the pre-commit hook of `.pre-commit-config.yaml`), `gitleaks git --redact --log-opts="--all"`: "86 commits scanned", "no leaks found" [run, contributor's laptop, 2026-12-05, local log `logs/commands/arman-32-02-gitleaks.txt`]. 86 is each commit of the history that is not a merge (`git rev-list --count --all --no-merges`); a merge commit adds no text of its own. Run again on 2026-12-07 after the merge of pull request #39 (`main` `7eab10a`), with the gitleaks of the pre-commit hook: "120 commits scanned", "no leaks found", exit code 0; `git rev-list --count --all --no-merges` gives 120 [run, contributor's laptop, local log `logs/commands/arman-36-07-gitleaks.txt`]. |

## Fresh clone (card RAG 10.2)

Live test L-fresh-01 (`TESTS.md`): a clone in a new folder, with only the README steps.

| Part | Steps of the README "Run it yourself" | Result |
| ---- | ------------------------------------- | ------ |
| 1    | 1 (sync, unit check, question check) and the chunks of step 3, with no API key | pass [run, contributor's laptop, 2026-12-07]: unit check 752 passed; dev 34 and test 40 questions valid; 82 baseline chunks. With no `.env`, `make index` stops with the names of the two missing keys. No step needed knowledge outside the README. |
| 2    | 2 to 6 with the API keys: index, ask, the dev evaluation, the ask page | not run: it needs the owner's API keys and makes paid calls |

Limit: the clone was on a laptop that had the project before. The uv cache and the Python 3.13 of that laptop were used; a new machine downloads them first.

## Failures and cards

None yet. A failure gets a card on the Development board, and this file names it.
