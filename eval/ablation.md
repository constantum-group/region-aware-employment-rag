# Ablation of the fixes (dev set)

Card RAG 7.6. Each fix version is the version before it plus one fix (D-new-fixes-01, ARCHITECTURE.md §2.30 to §2.34 and §5.5). Dev set only (R-08): the test set runs one time for `baseline` and one time for `fixed`.

Status: the versions are built and pass the unit tests. `fix4` ran on dev on 2026-12-05 (card RAG 7.5). The other fix versions did not run on dev yet. The runs need the API keys; the owner runs them with `make eval` and `make compare` (card RAG 5.8, ARCHITECTURE.md §2.21). This file then gets the numbers.

## 1. Versions

| Version      | Adds to the version before it                                                        | ARCHITECTURE.md |
| ------------ | ------------------------------------------------------------------------------------ | --------------- |
| `baseline`   | Fixed chunks of about 1,000 tokens, vector top 4, prompt "answer the question"       | §2.11 to §2.16  |
| `fix1`       | Section chunks of at most 500 tokens with a `[region] title › heading` header         | §2.30           |
| `fix2`       | Region filter: the asker region, else the region in the question                     | §2.31           |
| `fix3a`      | Hybrid search: FTS5 top 20 + vector top 20, reciprocal rank fusion (k = 60)           | §2.32           |
| `fix3b`      | Rerank of the fused top 20 with `claude-haiku-5-5`, keep the top 4                   | §2.33           |
| `fix3b-top6` | `fix3b` with the top 6 (multi-page questions)                                        | §2.33           |
| `fix4`       | Grounded prompt: numbered sources, a citation for each claim, exact refusal, JSON    | §2.34           |

## 2. Results on dev

Each value comes from `results/<version>/dev/table.csv` (card RAG 5.8). "Δ" is the change from the row before it. `fix3b-top6` is compared with `fix3b`.

| Version      | Correct (score) | Faithfulness | Hit@4 page | Hit@4 section | Answers with a citation | Supported citations | Correct refusals | False refusals | Wrong-region rate | Mean cost (USD) | Latency p50 / p95 (ms) |
| ------------ | --------------- | ------------ | ---------- | ------------- | ----------------------- | ------------------- | ---------------- | -------------- | ----------------- | --------------- | ---------------------- |
| `baseline`   | 0.667           | 0.660        | 12/12      | 12/12         | 0/12                    | none judged         | 0/3              | 0/12           | 1/4               | 0.000901        | 5011 / 7927            |
| `fix1`       | not run         | not run      | not run    | not run       | not run                 | not run             | not run          | not run        | not run           | not run         | not run                |
| `fix2`       | not run         | not run      | not run    | not run       | not run                 | not run             | not run          | not run        | not run           | not run         | not run                |
| `fix3a`      | not run         | not run      | not run    | not run       | not run                 | not run             | not run          | not run        | not run           | not run         | not run                |
| `fix3b`      | not run         | not run      | not run    | not run       | not run                 | not run             | not run          | not run        | not run           | not run         | not run                |
| `fix3b-top6` | not run         | not run      | not run    | not run       | not run                 | not run             | not run          | not run        | not run           | not run         | not run                |
| `fix4`       | 0.833           | 0.670        | 12/12      | 12/12         | 12/12                   | 28/49               | 3/3              | 0/12           | 0/4               | 0.001167        | 6254 / 8037            |

The `baseline` row is the committed run of `results/baseline/dev/table.md` (commit `cbefa6f`, 2026-12-04) [run]. Its values are the judge labels. The owner's reviewed hand labels give correctness 0.750 and wrong-region 0/4 (`eval/judge-check.md`). The same config gave correctness 0.750 and wrong-region 0/4 on its first run (handover 27 v2), so a fix must beat this variation. Compare each fix with this committed run, not with a new baseline run.

The `fix4` row is the run of commit `af7e8bc` (2026-12-05) [run, `results/fix4/dev/table.md`]. Its Δ to `fix3b` is not known yet, because `fix3b` did not run. The comparison with `baseline` is in `results/compare/baseline_vs_fix4_dev.md` [run]. That delta holds all four fixes, not the grounded prompt alone (D-new-fixes-01):
- correctness 0.667 → 0.833 (wrong answers 3 → 0; multi 0.333 → 0.833);
- correct refusals 0/3 → 3/3, with no false refusal (0/12);
- wrong-region answers 1/4 → 0/4, and other-region sources 1.000 → 0.000 on the trap questions. The baseline 1/4 is a judge error (`eval/judge-check.md`), so this change is not clear;
- answers with a citation 0/12 → 12/12, but only 28 of 49 citations are supported (0.571). Faithfulness has no clear change (0.660 → 0.670; trap 0.772 → 0.648);
- mean cost 0.000901 → 0.001167 USD, latency p50 5011 → 6254 ms.

Test T-fix4-08 (D-new-fix4-01): pass. All 15 replies are valid structured output, with no reply error and no stop.

## 3. Commands (owner, with the API keys)

For each version `V` in this order: `fix1`, `fix2`, `fix3a`, `fix3b`, `fix3b-top6`, `fix4`:

```bash
make chunk VERSION=V 2>&1 | tee -a logs/commands/ablation-V.txt
make index VERSION=V 2>&1 | tee -a logs/commands/ablation-V.txt
make eval VERSION=V SET=dev 2>&1 | tee -a logs/commands/ablation-V.txt
```

Then the compare of each pair (`baseline`→`fix1`, `fix1`→`fix2`, `fix2`→`fix3a`, `fix3a`→`fix3b`, `fix3b`→`fix3b-top6`, `fix3b`→`fix4`):

```bash
make compare A=<before> B=<after> SET=dev 2>&1 | tee -a logs/commands/ablation-compare.txt
```

The rerank test of D-new-libraries-03: run `fix3b` on dev 3 times (`make run VERSION=fix3b SET=dev FORCE=1` between the runs; the old results move to the `superseded` folder) and count the questions whose kept top 4 changes.

## 4. Decision rules (card RAG 7.6; PROPOSED, the owner decides)

1. A fix that does not make a metric better, or that makes the correct score or the wrong-region rate worse, is removed from `config/fixed.yaml`. This file says so in a row "removed" with the cause.
2. Between `fix3b` and `fix3b-top6`, the version with the better correct score on the multi questions stays; at the same score, the version with the lower cost stays.
3. `config/fixed.yaml` gets the values of the last version that stays. Then the owner freezes it and tags the code `fixed-v1` (ARCHITECTURE.md §7), before the one test run of `fixed`.
4. The dev set has 15 questions, so one question changes a rate by about 7 percentage points. A change of one question is written as "no clear change".
