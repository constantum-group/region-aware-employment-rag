# Acceptance check

Card RAG 10.1. The acceptance criteria are in PLAN.md §5 and in the project brief §9. Each row gives the result, the evidence and the date.

Status: 2026-12-05, on `main` `325e8fe` (tag `baseline-v1`) plus the branch `feat/final-cards`. Two criteria are not checked yet, because the test run of `fixed` (card RAG 8.1) is not done. The baseline test run (card RAG 6.2) is done.

| # | Criterion | Result | Evidence |
| - | --------- | ------ | -------- |
| 1 | The results table comes from one command. | pass for dev; not run for test | `make eval VERSION=<v> SET=<set>` runs, scores and writes `results/<v>/<set>/table.md` (ARCHITECTURE.md §2.21). The committed baseline dev table `results/baseline/dev/table.md` came from it [run, owner, `cbefa6f`, 2026-12-04]. The before-and-after table: `make compare A=baseline B=fixed SET=test` writes `results/comparison.md` (D-new-final-01, T-table-26). It runs after card RAG 8.1. |
| 2 | The test set is committed before any tuning. | pass | The tag `test-set-frozen` is the commit `b538b01` (2026-12-02 21:14 +0400) [verified, GitHub tags, 2026-12-05]. It is an ancestor of the baseline pipeline commit `ed4910e` and of the first fix commit `3787ba4` (`git merge-base --is-ancestor`) [run, 2026-12-05]. The commits before `b538b01` that change `config/`, `prompts/`, `src/ragdemo/index`, `retrieve`, `generate` or `pipeline.py` are only setup and ingest commits (`83cc4ad`, `dce93b8`, `5abddc1`, `a9ea539`, `cbffe99`, `883a07d`); no pipeline existed before the freeze (`git log b538b01 -- <these paths>`) [run, 2026-12-05]. `questions/test.jsonl` and `eval/frozen.sha256` have no change after `b538b01` (`git diff b538b01 HEAD`), and `make check-frozen` passes [run, 2026-12-05]. |
| 3 | Each number in the README and in the video agrees with `results/comparison.md`. | not run | `results/comparison.md` does not exist yet (card RAG 8.2 needs the test runs). Then each number of the README "Results" section is compared with the file. The video is not made yet (Product operations board). |
| 4 | The Open Government Licence attribution statement is present. | pass | The sentence "Contains public sector information licensed under the Open Government Licence v3.0." is in `README.md` (section "Attribution" under "Data"), in `ATTRIBUTION.md` (line 3) and in the app footer (`app/index.html` line 93) [verified, 2026-12-05]. |
| 5 | The repository history has no secrets. | pass | gitleaks 8.21.2 (the pre-commit hook of `.pre-commit-config.yaml`), `gitleaks git --redact --log-opts="--all"`: "86 commits scanned", "no leaks found" [run, contributor's laptop, 2026-12-05, local log `logs/commands/arman-32-02-gitleaks.txt`]. 86 is each commit of the history that is not a merge (`git rev-list --count --all --no-merges`); a merge commit adds no text of its own. Run again after the last merge of the project. |

## Failures and cards

None yet. A failure gets a card on the Development board, and this file names it.
