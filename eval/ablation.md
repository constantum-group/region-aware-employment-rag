# Ablation of the fixes (dev set)

Card RAG 7.6. Each fix version is the version before it plus one fix (D-new-fixes-01, ARCHITECTURE.md §2.30 to §2.34 and §5.5). Dev set only (R-08): the test set runs one time for `baseline` and one time for `fixed`.

Status: each version ran on dev on 2026-12-05: `fix4` in card RAG 7.5 (commit `af7e8bc`), the other versions in cards RAG 7.1 to 7.4 (commit `4b11b43`, the same code; `4b11b43` adds only the fix4 results). The owner decided to remove the reranker from `fixed` (D-new-libraries-03, §2.3). The proposal for `config/fixed.yaml` is card RAG 7.6.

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
| `fix5`       | `fix3a` + the grounded prompt `grounded-v2` (fix4 rules + causes B and C of §6); no reranker | §2.35 |
| `fix5-top8`  | `fix5` with the top 8                                                                | §2.35, §5.5     |
| `fix6`       | `fix5-top8` with `answer_effort: low` (a model setting, not a RAG fix; card RAG 7.7). Dropped (§2.7) | §5.5 |
| `fix7`       | `fix5-top8` with the grounded prompt `grounded-v3` (+ a rule for complete answers; card RAG 7.9) | §2.36 |
| `fix8`       | `fixed` with a page cap and a section-title list in the fusion (card RAG 12.4). Tested offline only; no setting passed the selection rule, so it was not built (§2.10) | none |
| `fix9a`      | `fixed` with `claude-haiku-5-5`, thinking `disabled`, and the reply `{"answer"}` only (`grounded-v4`); first words measured through `answer_stream()` (card RAG 12.5). Dropped (§2.11) | §2.38 |
| `fix9b`      | `fix9a` with `claude-sonnet-5-5`, thinking `between_tools` (card RAG 12.5). Selected as the candidate for card RAG 12.8 (§2.11, D-new-fixedv2-09) | §2.38 |
| `fix10`      | `fix9b` with a search line for each chunk (Claude Haiku 5.5) in the keyword search (card RAG 12.8). Kept; its values are `fixed-v2` (§2.12, D-new-fixedv2-11) | §2.40 |

## 2. Results on dev

Each value comes from `results/<version>/dev/table.csv` (card RAG 5.8). "Δ" is the change from the row before it. `fix3b-top6` is compared with `fix3b`.

| Version      | Correct (score) | Faithfulness | Hit@4 page | Hit@4 section | Answers with a citation | Supported citations | Correct refusals | False refusals | Wrong-region rate | Mean cost (USD) | Latency p50 / p95 (ms) |
| ------------ | --------------- | ------------ | ---------- | ------------- | ----------------------- | ------------------- | ---------------- | -------------- | ----------------- | --------------- | ---------------------- |
| `baseline`   | 0.667           | 0.660        | 12/12      | 12/12         | 0/12                    | none judged         | 0/3              | 0/12           | 1/4               | 0.000901        | 5011 / 7927            |
| `fix1`       | 0.708           | 0.531        | 12/12      | 11/12         | 0/12                    | none judged         | 0/3              | 0/12           | 0/4               | 0.000484        | 3962 / 6427            |
| `fix2`       | 0.667           | 0.554        | 12/12      | 11/12         | 0/12                    | none judged         | 0/3              | 0/12           | 0/4               | 0.000521        | 4740 / 8374            |
| `fix3a`      | 0.750           | 0.568        | 12/12      | 11/12         | 0/12                    | none judged         | 0/3              | 0/12           | 0/4               | 0.000486        | 3580 / 7653            |
| `fix3b`      | 0.833           | 0.579        | 12/12      | 12/12         | 0/12                    | none judged         | 0/3              | 0/12           | 0/4               | 0.001279        | 7261 / 10378           |
| `fix3b-top6` | 0.833           | 0.604        | 12/12      | 12/12         | 0/12                    | none judged         | 0/3              | 0/12           | 0/4               | 0.001288        | 6434 / 10614           |
| `fix4`       | 0.833           | 0.670        | 12/12      | 12/12         | 12/12                   | 28/49               | 3/3              | 0/12           | 0/4               | 0.001167        | 6254 / 8037            |
| `fix5` (run 3 of 3) | 0.750    | 0.847        | 12/12      | 11/12         | 12/12                   | 69/94               | 3/3              | 0/12           | 0/4               | 0.000696        | 5763 / 7968            |
| `fix5-top8` (run 3 of 3) = `fixed` | 0.833 | 0.777 | 12/12 | 12/12         | 12/12                   | 65/86               | 3/3              | 0/12           | 0/4               | 0.000804        | 5995 / 8792            |

The rows `fix5` and `fix5-top8` are the third of 3 runs of each version (§2.4) [run, `results/<version>/dev/table.md`; runs 1 and 2 in `results/<version>/dev/superseded/`; logs `logs/commands/201-dev-runs.txt`, `202-noise-runs.txt`, `203-noise-resume.txt`, 2026-12-05]. Their `run.json` gives commit `e45810b` and the list of the files that were not committed yet. Those files are the code of this card: `logs/commands/202-hashes.txt` has their sha256 at the runs, and the merge commit of card RAG 7.6 has the same code, prompt and config bytes, except `config/fixed.yaml` (the freeze, not used by these runs) and one comment in `src/ragdemo/settings.py` (checked before the merge: `logs/commands/204-verify.txt`, with the file of the runs in `logs/commands/204-settings-at-runs.py`).

The `baseline` row is the committed run of `results/baseline/dev/table.md` (commit `cbefa6f`, 2026-12-04) [run]. Its values are the judge labels. The owner's reviewed hand labels give correctness 0.750 and wrong-region 0/4 (`eval/judge-check.md`). The same config gave correctness 0.750 and wrong-region 0/4 on its first run (handover 27 v2), so a fix must beat this variation. Compare each fix with this committed run, not with a new baseline run.

The rows `fix1` to `fix3b-top6` are the runs of commit `4b11b43` (2026-12-05) [run, `results/<version>/dev/table.md`, log `logs/commands/191-ablation-start.txt`]. The `fix3b` row is the third of the 3 runs of the rerank test (§2.3). The first two runs are in `results/fix3b/dev/superseded/` and have no scores.

The `fix4` row is the run of commit `af7e8bc` (2026-12-05) [run, `results/fix4/dev/table.md`]. The comparison with `baseline` is in `results/compare/baseline_vs_fix4_dev.md` [run]. That delta holds all four fixes, not the grounded prompt alone (D-new-fixes-01):
- correctness 0.667 → 0.833 (wrong answers 3 → 0; multi 0.333 → 0.833);
- correct refusals 0/3 → 3/3, with no false refusal (0/12);
- wrong-region answers 1/4 → 0/4, and other-region sources 1.000 → 0.000 on the trap questions. The baseline 1/4 is a judge error (`eval/judge-check.md`), so this change is not clear;
- answers with a citation 0/12 → 12/12, but only 28 of 49 citations are supported (0.571). Faithfulness has no clear change (0.660 → 0.670; trap 0.772 → 0.648);
- mean cost 0.000901 → 0.001167 USD, latency p50 5011 → 6254 ms.

Test T-fix4-08 (D-new-fix4-01): pass. All 15 replies are valid structured output, with no reply error and no stop.

### 2.1 Step deltas

Each line is the change from the version before it [run, `results/compare/<A>_vs_<B>_dev.md`]. The dev set has 12 answerable questions, so one question changes the correct score by about 0.04 to 0.08. A change of one question is "no clear change" (§4 rule 4).

| Step                    | Correct (score)       | Correct / partial / wrong | Faithfulness          | Hit@4 section | Other effect                                                 | Mean cost (USD)        | Latency p50 (ms) |
| ----------------------- | --------------------- | ------------------------- | --------------------- | ------------- | ------------------------------------------------------------ | ---------------------- | ---------------- |
| `baseline` → `fix1`     | 0.667 → 0.708         | 7/2/3 → 8/1/3             | 0.660 → 0.531         | 12 → 11       | All gold sections (multi) 3/3 → 0/3; trap faithfulness 0.772 → 0.530 | 0.000901 → 0.000484    | 5011 → 3962      |
| `fix1` → `fix2`         | 0.708 → 0.667         | 8/1/3 → 7/2/3             | 0.531 → 0.554         | 11 → 11       | Other-region sources (trap) 1.000 → 0.000; all gold sections 0/3 → 2/3 | 0.000484 → 0.000521    | 3962 → 4740      |
| `fix2` → `fix3a`        | 0.667 → 0.750         | 7/2/3 → 7/4/1             | 0.554 → 0.568         | 11 → 11       | Wrong answers 3 → 1                                          | 0.000521 → 0.000486    | 4740 → 3580      |
| `fix3a` → `fix3b`       | 0.750 → 0.833         | 7/4/1 → 10/0/2            | 0.568 → 0.579         | 11 → 12       | All gold sections 2/3 → 3/3; unanswerable hedged 2/3 → 3/3   | 0.000486 → 0.001279    | 3580 → 7261      |
| `fix3b` → `fix3b-top6`  | 0.833 → 0.833         | 10/0/2 → 9/2/1            | 0.579 → 0.604         | 12 → 12       | Multi correctness 0.667 → 0.833                              | 0.001279 → 0.001288    | 7261 → 6434      |
| `fix3b` → `fix4`        | 0.833 → 0.833         | 10/0/2 → 8/4/0            | 0.579 → 0.670         | 12 → 12       | Correct refusals 0/3 → 3/3; answers with a citation 0/12 → 12/12 | 0.001279 → 0.001167    | 7261 → 6254      |

Notes for card RAG 7.6:
- The baseline wrong-region answer (1/4) is a judge error (`eval/judge-check.md`). So "wrong-region 1/4 → 0/4" at `fix1` is not a real change.
- Faithfulness goes down most at `fix1` (0.660 → 0.531; trap 0.772 → 0.530), and it does not get back to the baseline value before `fix4`. The section chunks are the first place to look for the cause.
- `fix2` makes the correct score lower by one answer (correct → partial). Under §4 rule 1 this removes the fix; under §4 rule 4 it is "no clear change". `fix2` is the only step that removes the other-region sources (1.000 → 0.000). The owner decides this in card RAG 7.6.

### 2.2 Cost and latency of the rerank call

[run, `logs/calls.jsonl`, the 75 calls with the purpose `rerank`: 3 runs of `fix3b`, `fix3b-top6`, `fix4`]. Mean USD 0.000751 for each call, 4,985 input tokens (D-new-libraries-03 estimated about 21,000). Latency p50 2,848 ms, p95 3,583 ms. The rerank call is the main part of the added cost and latency of `fix3b`.

### 2.3 Rerank test (D-new-libraries-03)

`fix3b` ran 3 times on dev at the same commit [run, `logs/commands/191-ablation-start.txt`, script `logs/commands/191-rerank-stability.py`]:
- The kept top 4 changes between the runs for 11 of 15 questions. 1 more question keeps the same 4 chunks in a different order. The rule of the test is "2 or more", so the test shows that option (a) is wrong.
- Each run has the gold page in the top 4 for 12 of 12 answerable questions, and all gold pages for 10 of 12 [run, page match of ARCHITECTURE.md §2.17 on the 3 output files]. Section hits are known only for run 3 (12/12), because only run 3 is scored.
- The Voyage comparison of the test did not run: it needs a third provider and its key.

Owner decision, 2026-12-05: remove the reranker from `fixed`. Reasons: the gain of `fix3b` over `fix3a` is one question (no clear change); the cost is 2.6 times and the latency p50 is 2 times; the kept chunks change between runs. `fixed` is then `fix3a` + the grounded prompt. The `fix4` row holds the reranker, so card RAG 7.6 needs one new dev run of `fix3a` + the grounded prompt before the freeze of `config/fixed.yaml`.

### 2.4 Three runs of `fix5` and `fix5-top8`, and the selection of `fixed` (D-new-fixedv1-06, D-new-fixedv1-07)

Each version ran 3 times on dev with the same code, chunks and index [run, the tables of §2 and `superseded/`]. "Points" = correct score × 12 answerable questions.

| Version | Correct (score) runs 1, 2, 3 → mean | C / P / W (sum of 3 runs) | Faithfulness runs → mean | Supported citations (3 runs) | Hit@4 section, all gold sections | Mean cost (USD) |
| --- | --- | --- | --- | --- | --- | --- |
| `fix5` | 0.667, 0.583, 0.750 → 0.667 (8.0 points) | 21 / 6 / 9 | 0.813, 0.829, 0.847 → 0.830 | 205/261 (0.785) | 11/12 and 2/3 in each run | 0.000664 |
| `fix5-top8` | 0.792, 0.833, 0.833 → 0.819 (9.8 points) | 25 / 9 / 2 | 0.781, 0.801, 0.777 → 0.786 | 195/251 (0.777) | 12/12 and 3/3 in each run | 0.000778 |
| `baseline` (3 runs, D-new-fixedv1-02) | 0.750, 0.667, 0.833 → 0.750 | — | 0.660 and 0.658 (the 2 runs with faithfulness) | none judged | 12/12 | 0.000901 |

- Spread (noise, D-new-fixedv1-02): correctness moves by 0.167 in the runs of `fix5` and of `baseline`, and by 0.042 in the runs of `fix5-top8`. Faithfulness moves by 0.034 (`fix5`) and 0.024 (`fix5-top8`).
- The ranges do not overlap: each `fix5` run has a higher faithfulness than each `fix5-top8` run, and each `fix5-top8` run has a higher correct score than each `fix5` run.
- The cause of the lower correct score of `fix5`: mostly retrieval [run, `scores.jsonl` of the 6 runs]. In each `fix5` run, `d-trap-04` has no gold section in the top 4 (wrong in each run); `fix5-top8` finds a gold section for it in each run (correct in each run). `d-multi-02` misses one of its gold sections in each `fix5` run (partial, wrong, wrong) and none in the `fix5-top8` runs, but it is wrong in 2 of 3 `fix5-top8` runs too ("the contract means they have to work Sundays"; the right to opt out is in the sources): a model error. `d-trap-02` misses one gold section in each run of both versions (`fix5`: partial, wrong, wrong; `fix5-top8`: partial in each run).
- The rule of D-new-final-02 selects `fix5`: higher faithfulness, and the correct score is lower by 1.8 points (limit 2). The mean correct score of `fix5` (0.667) is lower than that of `baseline` (0.750).
- Selection (owner, 2026-12-05, D-new-fixedv1-07): `fixed` = `fix5-top8`. `config/fixed.yaml` has the values of `config/fix5-top8.yaml`. Plan C (D-new-fixedv1-09, 2026-12-06) can replace it with `fix6` or `fix7` before the freeze and the tag `fixed-v1`.
- From `baseline` to `fixed`, means of the dev runs: correct 0.750 → 0.819; faithfulness 0.659 → 0.786; correct refusals 0/3 → 3/3; answers with a citation 0/12 → 12/12 (supported 0.777); mean cost 0.000901 → 0.000778 USD.

### 2.5 Where the time goes (latency split, no API call)

Each total latency of `outputs.jsonl` against the calls of `logs/calls.jsonl` inside the run window [run, script `logs/commands/205-latency.py`, output `logs/commands/205-latency.txt`, 2026-12-06]:

| Run | Total p50 / p95 (ms) | Answer call p50 / p95 (ms) | Answer call share | All other time (mean per question) | Output tokens of the answer call (mean) |
| --- | --- | --- | --- | --- | --- |
| `fix5-top8` run 1 | 5251 / 8614 | 5236 / 8594 | 99.6% | 19 ms | 1016 |
| `fix5-top8` run 2 | 5267 / 9065 | 5246 / 9046 | 99.6% | 18 ms | 1046 |
| `fix5-top8` run 3 | 5995 / 8792 | 5980 / 8772 | 99.7% | 17 ms | 1108 |
| `baseline` (latest run) | 5043 / 7455 | 5038 / 7450 | 99.9% | 7 ms | 919 |

- The Python code (region rules, the SQLite keyword search, the vector search, the fusion, the prompt, the parser) takes less than 20 ms for each question. The answer call to the model takes the rest.
- The runs have no embedding call for the questions (cached). A new question in the app adds one embedding call, about 0.3 s (`logs/calls.jsonl`, the embed call of 22 tokens: 264 ms).
- The visible answer of `fix5-top8` has a mean of about 670 characters (about 170 tokens), but the answer call writes about 1,050 output tokens: about 80% are thinking tokens (`answer_effort: medium`, D-new-setup-10). The refused questions (a short reply) take about 1.3 s.
- So the lever for latency is the thinking effort (or a cap on output tokens), not the code. A change of `answer_effort` makes `fixed` and `baseline` not comparable (D-new-setup-10, the header of `config/fixed.yaml`), so it is not used in `fixed-v1`. Streaming in the app shows the first words earlier but does not change these numbers.

### 2.6 Targets for the test run (D-new-fixedv1-08; written before card RAG 8.1)

The test run of `fixed` (one run, R-08) is compared with the committed test run of `baseline` (`results/baseline/test/`). These targets are fixed before the run and do not change after it.

| Metric (test set) | Pass | Reason |
| --- | --- | --- |
| Correct score | `fixed` higher than `baseline`. A difference of 0.10 or more is "clear"; a smaller one is "no clear change" in card RAG 8.2 | Dev spread of 3 runs: `fixed` 0.042, `baseline` 0.167 (§2.4) |
| Correct refusals (unanswerable) | All | Dev: 3/3 in each run |
| False refusals (answerable) | 1 or fewer | Dev: 0/12 in each run |
| Wrong-region answers (trap) | 0 | Dev: 0/4 in each run |
| Faithfulness | 0.85 or more (the owner's target, card comment of RAG 7.6); below it, RAG 8.2 gives the value as "below target" with the citation limit of `docs/limits.md` (cause A) | Dev mean 0.786 |
| Latency p95 | 10,000 ms or less | Dev p95 8,614 to 9,065 ms |
| Mean cost for each question | Not more than `baseline` | Dev: 0.000778 against 0.000901 USD |

### 2.7 `fix6`: low thinking effort (card RAG 7.7, D-new-fixedv1-11) — dropped

Run 1 of `fix6` on the 15 dev questions stopped at question 14 of 15 (`d-unanswerable-02`): the model gave `refused: true` with an answer that is not the exact refusal sentence, and the parser stopped the run (`GenerateError`, ARCHITECTURE.md §2.34) [run, `logs/commands/207-fix6.txt`, `results/fix6/dev/outputs.jsonl`, 2026-12-06].

| 13 saved answers of `fix6` against the 3 runs of `fix5-top8` | `fix5-top8` | `fix6` |
| --- | --- | --- |
| Latency p50, answered questions (ms) | 5,882 to 6,086 | 4,852 |
| Output tokens of the answer call, answered questions (mean) | 1,016 to 1,108 (all questions) | 848 |
| Reply errors | 0 in 45 answers | 1 in 14 calls |

- The keep rule of D-new-fixedv1-09 and T-fix6-02 needs runs with no reply error: `fix6` fails it. The gain is about 1 s at p50, not the 3 to 4 s of the estimate in §2.5: with `answer_effort: low` the model still writes about 850 output tokens for an answered question.
- `fixed` keeps `answer_effort: medium`. The latency of the app goes to card RAG 9.5 (streaming): the first words show before the answer call ends.

### 2.8 The 35-question dev set: `baseline` and `fix5-top8`, 3 runs each (card RAG 7.8, D-new-fixedv1-10)

Each version ran 3 times on the 35 dev questions (28 answerable: 12 single, 9 trap, 7 multi; 7 unanswerable) [run, `logs/commands/209-dev35.txt`, `results/<version>/dev/` and the 2 newest `superseded/` folders, 2026-12-06]. The 15-question tables of §2 and §2.4 are not comparable with these. "Points" = correct score × 28.

| Mean of 3 runs (spread) | `baseline` | `fix5-top8` |
| --- | --- | --- |
| Correct score | 0.786 (0.768 to 0.804), 22.0 points | 0.857 (0.839 to 0.875), 24.0 points |
| Correct / partial / wrong (sum of 3 runs, 84 answers) | 61 / 10 / 13 | 64 / 16 / 4 |
| Faithfulness | 0.674 (0.660 to 0.682) | 0.848 (0.836 to 0.861) |
| Supported citations | none judged | 447/552 (0.810) |
| Correct refusals (7 unanswerable) | 0/7 in each run (18 of 21 hedged, 3 answered) | 7/7 in each run |
| False refusals (28 answerable) | 0 | 1 in each run (`d-single-07`) |
| Wrong-region answers (9 trap) | 8 in 27 | 2 in 27 |
| Hit@4 section; all gold sections (multi) | 26/28; 6/7 | 27/28; 7/7 |
| Mean cost for each question (USD) | 0.000902 | 0.000740 |
| Latency p50 / p95 (ms, mean of runs) | 5,408 / 8,514 | 5,074 / 8,242 |

- The ranges of the runs do not overlap for the correct score and faithfulness: each `fix5-top8` run is higher than each `baseline` run. The difference of the correct score is 2.0 points (0.071).
- `fix5-top8` reaches the faithfulness target of about 0.85 on dev (0.848; §2.6).
- The false refusal of `d-single-07` (NI, the rest between shifts) is a retrieval miss in each run: the chunk "Daily rest - a break between working days" is not in the top 8, and 5 of the 8 sources come from the NI 48-hour-week page; with no source, the model refuses as the prompt says.
- The other answers that are not correct are mostly "partial": the answer leaves out a second option, a document or a first step that the gold answer has (`d-trap-02` the option of one week, `d-trap-06` the LRA certificate, `d-trap-03` try the employer first, `d-single-05` the day the notice starts). These are about 5 of 28 answers in each run, and they are the input of the quality step `fix7` (card RAG 7.9, §2.9).

### 2.9 `fix7` (`grounded-v3`) and the selection of `fixed` (card RAG 7.9, D-new-fixedv1-12, D-new-fixedv1-13)

3 runs of `fix7` on the 35 dev questions [run, `logs/commands/210-fix7.txt`, `results/fix7/dev/` and `superseded/`; selection `logs/commands/211-selection.json`, 2026-12-06].

| Mean of 3 runs (spread) | `fix5-top8` (§2.8) | `fix7` |
| --- | --- | --- |
| Correct score | 0.857 (0.839 to 0.875) | 0.851 (0.821 to 0.875) |
| Correct / partial / wrong (sum of 3 runs, 84 answers) | 64 / 16 / 4 | 67 / 9 / 8 |
| Faithfulness | 0.848 (0.836 to 0.861) | 0.864 (0.841 to 0.881) |
| Supported citations | 447/552 (0.810) | 552/681 (0.811) |
| Correct refusals; false refusals | 7/7 in each run; 3/84 | 7/7 in each run; 3/84 |
| Wrong-region answers (9 trap) | 2 in 27 | 1 in 27 |
| Hit@4 section; all gold sections (multi) | 27/28; 7/7 | 27/28; 7/7 |
| Mean cost for each question (USD) | 0.000740 | 0.000819 |
| Latency p50 / p95 (ms, mean of runs) | 5,074 / 8,242 | 6,012 / 9,147 |

- The keep rule of D-new-fixedv1-12 (written before the runs) selects `fix7`: its mean faithfulness (0.864) is higher than the highest `fix5-top8` run (0.861), and each target of §2.6 holds on dev (correct refusals 7/7, wrong region 1 against 2, p95 under 10 s in each run, cost under the baseline's 0.000902).
- The selection is close: the faithfulness gain is 0.003 above the limit, and the ranges of the runs overlap; the correct score is 0.006 lower; there are fewer partial answers (9 against 16) but more wrong answers (8 against 4); the answers are longer (p50 about 0.9 s more, cost 11% more).
- `config/fixed.yaml` = `config/fix7.yaml`, frozen at the tag `fixed-v1` (commit `1c6ed61`).
- The test run of `fixed` (card RAG 8.1) ran one time at `fixed-v1` on 2026-12-06 [run, `results/fixed/test/`]. The comparison with `baseline` and the result of each target of §2.6 are card RAG 8.2 (`results/comparison.md`).

### 2.10 `fixed` on the 34-question dev set and the `fix8` retrieval sweep (card RAG 12.4, D-new-fixedv1-14, D-new-fixedv2-06)

**Reference.** `fixed` ran 3 times on the 34 dev questions (27 answerable: 12 single, 8 trap, 7 multi; 7 unanswerable) [run, `logs/commands/225-start.txt`, `results/fixed/dev/` and the 2 `superseded/` folders, 2026-12-07]. Its chunks are the `fix7` chunks (same sha256). These are the reference numbers for `fixed-v2` (D-new-fixedv2-01). They are not comparable with the 35-question runs of §2.8 and §2.9.

| Mean of 3 runs (spread) | `fixed` | Target (D-new-fixedv2-03) |
| --- | --- | --- |
| Correct score | 0.883 (0.852 to 0.907) | 0.90 or more: not met |
| Correct / partial / wrong (sum of 3 runs, 81 answers) | 68 / 7 / 6 | — |
| Faithfulness | 0.869 (0.851 to 0.886) | 0.85 or more: met |
| Supported citations | 588/697 (0.844) | — |
| Correct refusals (7 unanswerable) | 7/7 in each run | all: met |
| False refusals (27 answerable) | 1 in each run (`d-single-07`) | 1 or fewer: met |
| Wrong-region answers (8 trap) | 1 in 24 (run 1) | 0: not met in run 1 |
| Hit@4 section; all gold sections (multi) | 26/27; 7/7 | — |
| Mean cost for each question (USD) | 0.000822 | 0.01 or less: met |
| Latency p50 / p95 (ms, mean of runs) | 6,194 / 9,676 | full answer p95 4,000 or less: not met |

- The answer call is 99.6% to 99.7% of the time of a question. The mean output is about 1,120 tokens, and the visible answer is about 240 tokens, so about 80% of the output is thinking [run, `logs/commands/225-latency.txt`].
- The same config on the 35-question runs of 2026-12-06, without `d-trap-07`, gave a mean correct score of 0.846 (D-new-fixedv1-14). The retrieval is the same in each run, so the difference (0.037, about 1 answer of 27) is the variation of the answer model and the judge between days. A difference of 1 answer or less between versions is "no clear change" (§4 rule 4).

**`fix8` sweep.** `logs/commands/225-sweep.py` rebuilt the retrieval of `fixed` without an answer call and checked it: it gives the committed `fix7` top 8 for all 34 questions. Then it scored 20 settings on the 27 answerable questions with the hit metric of the scorer (ARCHITECTURE.md §2.17): `page_cap` (off, 4, 3, 2 chunks of one page URL in the top 8) × a third fusion list over the section titles (off; BM25 or title embeddings, weight 0.5 or 1.0) [run, `logs/commands/225-sweep.txt` and `225-sweep.json`, 2026-12-07; the title embeddings cost USD 0.000106].

| Setting | Section hit | All gold sections | Sum of first-gold ranks | Gains | Losses |
| --- | --- | --- | --- | --- | --- |
| `fixed` (no cap, no title list) | 26 | 24 | 61 | — | — |
| no cap, title vector 0.5 | 26 | 24 | 61 | d-single-07 | d-trap-06, d-trap-08 |
| cap 4, no title list | 25 | 23 | 96 | — | d-trap-08 |
| cap 4, title vector 0.5 (best) | 27 | 24 | 58 | d-single-07 | d-trap-08 |
| cap 3, no title list | 26 | 22 | 94 | d-single-07 | d-trap-08, d-multi-02, d-multi-06 |
| cap 2, no title list | 26 | 20 | 90 | d-single-07 | 5 questions |
| any setting with the BM25 title list | 22 to 26 | 17 to 24 | 77 to 221 | d-trap-02 or none | 1 to 7 questions |

- Each changed setting loses a gold section that `fixed` finds. The selection rule of D-new-fixedv2-06 (written before the sweep) permits no loss, so it selects `fixed`: `fix8` makes no retrieval change.
- The best setting (cap 4, title vector 0.5) moves the gold section of `d-single-07` (the only false refusal) from rank 10 to rank 6. But `d-trap-08` loses one of its 2 gold sections: its answer is on one page of 22 chunks, and the cap removes the second section. With the cap, 2 questions get only 7 sources, because the 40 candidates come from too few pages.
- A page cap helps a question whose answer is on a page that the search does not prefer, and it hurts a question whose answer is on one long page. The dev set has both kinds.
- The words of a section title do not help: no dev question that the retrieval misses uses the words of its gold title.
- The 6 wrong answers of the reference runs: `d-single-07` 3 times (the retrieval miss: a refusal), `d-multi-02` 2 times and `d-trap-01` 1 time (the gold section was in the sources: answer errors). The 7 partial answers are `d-trap-02` and `d-trap-06` in each run and `d-multi-02` once [run, `results/fixed/dev/scores.jsonl` and `superseded/`]. So 1 question of 27 is lost to the retrieval; the other losses come from the answer. The next steps of `fixed-v2` are the answer model and the latency (`fix9a`, `fix9b`, card RAG 12.5).
- No `config/fix8.yaml` and no `fix8` runs: with no retrieval change, `fix8` = `fixed`.

### 2.11 `fix9a` and `fix9b`: answers with no thinking (card RAG 12.5, D-new-fixedv2-07, D-new-fixedv2-09)

Each version ran 3 times on the 34 dev questions at commit `5811dac` [run, `logs/commands/229-fix9a.txt` (fix9a runs 1 to 3; the score of run 3 stopped on an OpenAI HTTP 504 in a judge call), `logs/commands/230-fix9.txt` (score of fix9a run 3, fix9b runs 1 to 3), `results/fix9a/dev/`, `results/fix9b/dev/` and their `superseded/` folders, 2026-12-07]. The retrieval and the chunks are those of `fixed` (`cmp` of `chunks.jsonl`: same bytes), so each difference comes from the answer call. `fixed` is the reference of §2.10.

| Mean of 3 runs (spread) | `fixed` (§2.10) | `fix9a` (Haiku 5.5, no thinking) | `fix9b` (Sonnet 5.5, no thinking) | Target (D-new-fixedv2-03) |
| --- | --- | --- | --- | --- |
| Correct score | 0.883 (0.852 to 0.907) | 0.833 (0.796 to 0.870) | 0.889 (0.870 to 0.907) | 0.90: not met by any |
| Correct / partial / wrong (sum of 3 runs, 81 answers) | 68 / 7 / 6 | 64 / 7 / 10 | 68 / 8 / 5 | — |
| Faithfulness | 0.869 (0.851 to 0.886) | 0.764 (0.753 to 0.775) | 0.840 (0.839 to 0.842) | 0.85: met by `fixed` only |
| Supported citations | 588/697 (0.844) | 452/586 (0.771) | 579/680 (0.851) | — |
| Correct refusals (judge, 7 unanswerable) | 7/7 in each run | 7/7 in each run | 7/7 in each run | all: met |
| Refusals with the exact sentence (7 unanswerable) | 7/7 in each run | 5/7 in each run | 7/7 in each run | R-02 |
| False refusals (27 answerable) | 1 in each run | 1, 1, 0 | 1 in each run | 1 or fewer: met |
| Wrong-region answers (8 trap) | 1 in 24 | 1 in 24 | 0 in 24 | 0: met by `fix9b` only |
| Mean cost for each question (USD) | 0.000822 | 0.000382 | 0.007701 | 0.01: met |
| Full answer p50 / p95 (ms) | 6,194 / 9,676 | 2,089 / 3,048 | 2,703 / 4,097 | p95 4,000: met by `fix9a`; `fix9b` 3,890 to 4,317 |
| First words p50 / p95 (ms) | not measured (app: 4,500) | 1,286 / 1,437 | 1,139 / 1,433 | p50 1,500: met |
| Output tokens of the answer call (mean) | about 1,120 | about 251 | about 258 | T-fix9-08: below 500 |

- Speed: with no thinking, the answer call writes about 250 output tokens in place of about 1,120 [run, `logs/commands/230-latency-fix9a.txt`, `230-latency-fix9b.txt`]. The answer call is still 99.1% to 99.4% of the time of a question. The first words come after about 1.1 to 1.3 s; the eval questions have their embedding in the cache, so a new question in the app adds about 0.3 s (§2.5).
- `fix9a` quality: 4 more wrong answers than `fixed` in 81, and faithfulness lower by about 0.10 (the ranges do not overlap). The answers that went wrong are reasoning errors on the facts of the asker (`d-trap-05`: the 1994 rule applied, then not applied, to a 1996 start; `d-trap-01`: "Yes, your employer can make you" for a protected long-standing shop worker) and rules without their condition (`d-trap-05`: no "unless Sunday is the only day", no 1-month notice) [run, `scores.jsonl` of the runs].
- `fix9a` refusals: `d-unanswerable-02` and `d-unanswerable-06` get "The sources do not cover …, so this isn't covered by these documents." in each of the 3 runs; `refused` is false for them. This is more than 1 in a run, so the test of D-new-fixedv2-07 item B shows that the reply with no `refused` field does not keep R-02 with Haiku 5.5 and no thinking. `fix9b` gives the exact sentence for each unanswerable question in each run (and for `d-single-07`, the retrieval miss), so the test passes with Sonnet 5.5.
- `fix9b` quality: the correct score is the same as `fixed` (68 correct answers in 81 in each case; no clear change). Faithfulness is lower by about 0.03, and the ranges do not overlap (`fixed` 0.851 to 0.886, `fix9b` 0.839 to 0.842). Supported citations are about the same (0.851 against 0.844). No wrong-region answer in 24.
- `fix9b` cost: 9.4 times `fixed` (Sonnet 5.5 price USD 2 / 10 for 1 million tokens), below the target of USD 0.01.
- Test of D-new-fixedv2-01 ("no candidate reaches a correct score of 0.90 and a faithfulness of 0.85"): it holds for both candidates. Owner decision (D-new-fixedv2-09): `fix9b` goes on to card RAG 12.8 (`fix10`); `fix9a` is dropped; no `grounded-v5`.
- Spend of the 6 runs and the scores: USD 0.67 (the model check and fix9a runs 1 to 3, handover 41) and USD 1.73 (score of fix9a run 3 and the fix9b runs) [run, `make costs` in `229-fix9a.txt` and `230-fix9.txt`].

### 2.12 `fix10`: search lines in the keyword search, and the selection of `fixed-v2` (card RAG 12.8, D-new-fixedv2-10, D-new-fixedv2-11)

**Search lines.** `make context VERSION=fix10` wrote one line of 4 or 5 plain questions for each of the 437 chunks with Claude Haiku 5.5 (thinking disabled, the whole page as context): 1,466,787 input and 46,696 output tokens, USD 0.170027; 42 to 119 tokens for each line (mean 75) [run, `logs/commands/242-context.txt`, `242-sweep.txt`, 2026-12-08].

**Offline sweep** (`logs/commands/242-sweep.py`, the code of the project, no answer call; 27 answerable dev questions, top 8). The retrieval with no lines gave the top 8 of the committed `fixed` run for all 34 questions. The selection rule of D-new-fixedv2-06 was written before the sweep; as in that rule, a loss is a question that loses its section hit or its "all gold sections" [run, `242-sweep.txt`, `242-sweep.json`]:

| `context_use` | Section hit | All gold sections | Sum of first-gold ranks | First gold better / worse | Gains | Losses |
| --- | --- | --- | --- | --- | --- | --- |
| off (= `fixed`) | 26 | 24 | 61 | — | — | — |
| keyword (selected) | 27 | 25 | 48 | 6 / 3 | `d-single-07` (rank 10 → 2) | — |
| vector | 26 | 23 | 59 | 4 / 3 | — | `d-trap-08` |
| both | 27 | 25 | 51 | 6 / 4 | `d-single-07` | — |

**Dev runs.** 3 runs of `fix9b` and 3 of `fix10` (`context_use: keyword`) on the 34 dev questions, one after the other on 2026-12-08, at commit `bd5aa6c` with the fix10 files not yet committed (their sha256 was the same before and after the runs, `logs/commands/243-hashes.txt`) [run, `243-runs.txt`, `244-resume.txt`, `results/fix9b/dev/`, `results/fix10/dev/` and their `superseded/` folders]. The OpenAI judge stopped on HTTP 429 (no credits) in the score of `fix10` run 2; after new credits, the score went on from the judge cache (`244-resume.txt`).

| Mean of 3 runs (spread) | `fix9b` (2026-12-08) | `fix10` | Target (D-new-fixedv2-03) |
| --- | --- | --- | --- |
| Correct score | 0.858 (0.833 to 0.889) | 0.950 (0.944 to 0.963) | 0.90: met by `fix10` |
| Correct / partial / wrong (sum of 3 runs, 81 answers) | 63 / 13 / 5 | 75 / 4 / 2 | — |
| Faithfulness | 0.843 (0.827 to 0.855) | 0.847 (0.838 to 0.853) | 0.85: not met (`fix10` 0.003 below) |
| Supported citations | 578/662 (0.873) | 589/678 (0.869) | — |
| Section hit (27 answerable) | 26 in each run | 27 in each run | — |
| Correct refusals and the exact refusal sentence (7 unanswerable) | 7/7 in each run | 7/7 in each run | all: met |
| False refusals (27 answerable) | 1 in each run (`d-single-07`) | 0 in each run | 1 or fewer: met |
| Wrong-region answers (8 trap) | 0 in 24 | 0 in 24 | 0: met |
| Mean cost for each question (USD) | 0.007645 | 0.007599 | 0.01: met |
| Full answer p50 / p95 (ms) | 2,386 / 3,975 | 2,574 / 3,900 | p95 4,000: met (`fix10` runs 4,139, 3,841, 3,719) |
| First words p50 / p95 (ms) | 1,130 / 1,383 | 1,137 / 1,516 | p50 1,500: met |

- Keep rule of D-new-fixedv2-10 (written before the runs): `fix10` makes the correct score (+7.5 correct answers in 81, partial = 0.5) and the false refusals better; its faithfulness is not lower (+0.004); no wrong-region answer; 7/7 exact refusals in each run. `fix10` is kept.
- The gain is larger than `d-single-07` alone (1 answer in 27 = 0.037): the keyword search changes the top 8 of each question. The 3 `fix9b` runs of 2026-12-08 (0.858) are below its 3 runs of 2026-12-07 (0.889), so a part of the difference can be run noise (§4 rule 4).
- Selection of `fixed-v2`: `fix10` meets each target except faithfulness (0.847 against 0.85). By D-new-fixedv2-10 the owner decided: `fixed-v2` = `fix10` (D-new-fixedv2-11). `config/fixed-v2.yaml` has its values; tag `fixed-v2`.
- Spend of card RAG 12.8: USD 3.230941 (`make costs` USD 9.750257 → 12.981198): the lines USD 0.17, the 6 runs, their scores and the sweep embeddings USD 3.06 [run, `make costs` in `242-start.txt`, `243-runs.txt`, `244-resume.txt`].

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

## 4. Decision rules (card RAG 7.6; ACCEPTED 2026-12-05, decided by the agent at the owner's request; rule 1 changed, D-new-fixedv1-05)

1. A fix that does not make a metric better, or that makes the correct score or the wrong-region rate worse by two answers or more, is removed from `config/fixed.yaml`. This file says so in a row "removed" with the cause.
2. Between `fix3b` and `fix3b-top6`, the version with the better correct score on the multi questions stays; at the same score, the version with the lower cost stays.
3. `config/fixed.yaml` gets the values of the last version that stays. Then the owner freezes it and tags the code `fixed-v1` (ARCHITECTURE.md §7), before the one test run of `fixed`.
4. The dev set has 15 questions, so one question changes a rate by about 7 percentage points. A change of one question is written as "no clear change".

## 5. Proposal for `fixed` (card RAG 7.6)

Owner decisions, 2026-12-05 (decided by the agent at the owner's request): items a to d ACCEPTED as D-new-final-02, with two additions. fix5 and fix5-top8 use the prompt `grounded-v2`, which adds the rules of causes B and C of §6 (D-new-fixedv1-01). The selected version runs 2 more times on dev for its spread (D-new-fixedv1-02). Cause A stays a limit of the metric (D-new-fixedv1-03, `docs/limits.md` §1). §6 "Proposal" is replaced by these decisions. Result: both versions ran 3 times (D-new-fixedv1-06), and `fixed` = `fix5-top8` (D-new-fixedv1-07, §2.4).

Written by the contributor's agent on 2026-12-05 from the runs of §2. No API call. It answers handover 33 §4 item 2. The decision is D-new-final-02.

| Version      | In `fixed`? | Cause |
| ------------ | ----------- | ----- |
| `fix1`       | yes         | Correct 0.667 → 0.708 (no clear change), cost 0.000901 → 0.000484 USD, latency p50 5011 → 3962 ms. The region header is necessary for the region rule of the prompt. Faithfulness goes down (item b); `fix5-top8` tests the cause. |
| `fix2`       | yes         | Item a. |
| `fix3a`      | yes         | Wrong answers 3 → 1 at the same cost. |
| `fix3b`      | removed     | Owner decision D-new-libraries-03: one question better, 2.6 times the cost, 2 times the latency, unstable top 4 (§2.3). |
| `fix3b-top6` | removed     | It needs the reranker of `fix3b`. Its idea (more chunks) goes to `fix5-top8` (item c). |
| `fix4`       | the prompt only | Correct refusals 0/3 → 3/3 and citations 12/12; these come only from the prompt (§2.1, `fix3b` → `fix4`). |

**a. fix2.** Recommendation: keep it. The correct score goes down by one answer (0.708 → 0.667, correct → partial), and §4 rule 4 calls that "no clear change". `fix2` is the only step that removes the sources of the other region (trap 1.000 → 0.000), and the wrong region is the first failure cause of the baseline (`eval/error-analysis.md` §1). Proposed change of §4 rule 1: "worse" means worse by two answers or more, so that rule 1 and rule 4 agree.

**b. Faithfulness drop at fix1.** Cause (most probable): the source text that the answer model gets is about 5 times shorter. The fix1 chunks have a mean of 149 tokens (median 128); the baseline chunks have a mean of 742 (median 887) [run, `data/index/<v>/chunks.jsonl`, tiktoken `cl100k_base`]. With `top_k` 4, the answer model gets about 600 tokens of sources in place of about 3,000. The baseline prompt does not tell the model to use only the sources, so it adds facts from its own knowledge, and Ragas counts those statements as not supported. Evidence:
- The 4 largest drops: d-trap-04 0.93 → 0.42 (gold section not retrieved), d-single-04 0.79 → 0.30, d-multi-03 0.60 → 0.33 and d-trap-02 0.96 → 0.71 (not all gold sections retrieved) [run, `results/<v>/dev/scores.jsonl`]. 9 of 12 answerable questions go down.
- All gold sections of the multi questions: 3/3 → 0/3 at fix1 (§2.1).
- The grounded prompt (fix4) brings faithfulness back to 0.670 because it tells the model to use only the sources.
- Not the judge: the judge model and prompt are the same for each version. Not the header alone: the header is about 10 tokens of each chunk.
The test is `fix5-top8` (item c): if more chunks raise faithfulness, the cause is confirmed.

**c. top_k.** Proposal: a dev run with `top_k` 8 (`config/fix5-top8.yaml`), not 6. 8 chunks of fix1 give about 1,200 tokens, still less than half the baseline source text; 6 give about 900. The fusion gives 20 candidates, so 8 is possible with no other change.

**d. The new dev runs (owner, paid, about USD 0.12 each).** `config/fix5.yaml` = `fix3a` + `prompt: grounded-v2` (the `fixed` candidate of handover 33, with the prompt of D-new-fixedv1-01). `config/fix5-top8.yaml` = `fix5` + `top_k: 8`. Commands:

```bash
make chunk VERSION=fix5 && make index VERSION=fix5 && make eval VERSION=fix5 SET=dev
make chunk VERSION=fix5-top8 && make index VERSION=fix5-top8 && make eval VERSION=fix5-top8 SET=dev
make compare A=fix3a B=fix5 SET=dev
make compare A=fix5 B=fix5-top8 SET=dev
```

The chunks of fix5 are the chunks of fix1, so the embedding cache makes the index free. After the runs, `config/fixed.yaml` gets the values of the selected version (D-new-final-02), and the owner tags `fixed-v1`.

## 6. Unsupported citations of `fix4` (handover 32, item 5)

Source: the 21 citation pairs with the label `not_supported` in `results/fix4/dev/scores.jsonl` (commit `4b11b43`), read with the reason of the judge. No API call. Each pair has one cause; the cause is a judgement of one person from the claim and the reason [run, 2026-12-05].

| Cause | Pairs | Questions | Fault of the answer? | Change that is necessary |
| ----- | ----- | --------- | -------------------- | ------------------------ |
| A. The claim includes a fact of the asker (shift length, a date, a country, the length of employment) that is in the question, not in the passage | 5 | d-single-01, d-single-02, d-single-04, d-single-05, d-multi-03 | No. The citation judge gets the passage, not the question (ARCHITECTURE.md §2.20 Part B) | Owner decision: give the question to the citation judge. This changes the metric, so the baseline and each fix must be scored again (judge cache: no new answer call) |
| B. One sentence has facts from two or more sources; each marker is checked against its own passage only | 9 | d-single-04, d-trap-04, d-multi-01, d-multi-03 | Partly. The sentence can be true, but no one passage supports all of it | Prompt: one fact in each sentence, with the marker of the source that states that fact |
| C. The answer gives the rule with a different scope from the source: it leaves out a condition or an exception (shop and betting workers only; Sunday-only contracts; political violence in NI; before 24 weeks), or adds one that the passage does not give ("spontaneous", "or discovered") | 7 | d-trap-01, d-trap-02, d-trap-03, d-multi-02 | Yes | Prompt: keep each condition and exception that the source gives for a rule |

- Cause C is only in the trap and multi questions. This agrees with the trap faithfulness change 0.772 → 0.648 (section 2).
- Cause A and cause B are 14 of 21 pairs. The supported share 28 of 49 (0.571) is therefore not only a fault of the answers.
- The step runs of `fix1` to `fix3b` show if the chunk borders also cause B or C (a condition in a different chunk from its rule).

Proposal (PROPOSED, the owner decides with the step runs): if the step runs do not show a different cause, `prompts/fixed.txt` gets the two rules of causes B and C before the freeze of `config/fixed.yaml`, and `fix4` runs again on dev to measure them. The citation judge change of cause A is a separate decision of the owner.

## 7. The test run: `baseline` and `fixed` (card RAG 8.2)

Source: `results/comparison.md`, written by `make compare A=baseline B=fixed SET=test` from the one test run of each version (R-08): `baseline` at `325e8fe` (2026-12-05), `fixed` at `1c6ed61` (tag `fixed-v1`, 2026-12-06), both with `forced: false` [run, contributor's laptop, 2026-12-07]. No API call. The pipeline does not change after this section (R-08).

### 7.1 The targets of §2.6

The targets were written before the test run (D-new-fixedv1-08). They do not change after it.

| Metric (test set)               | Target                       | `baseline`       | `fixed`          | Result |
| ------------------------------- | ---------------------------- | ---------------- | ---------------- | ------ |
| Correct score (33 answerable)   | higher; +0.10 or more "clear" | 0.712            | 0.833            | pass, clear (+0.121) |
| Correct refusals (7)            | all                          | 0/7              | 7/7              | pass   |
| False refusals (33)             | 1 or fewer                   | 0/33             | 2/33             | **fail** |
| Wrong-region answers (10 trap)  | 0                            | 5/10             | 0/10             | pass   |
| Faithfulness                    | 0.85 or more                 | 0.721            | 0.799            | **below target** |
| Latency p95                     | 10,000 ms or less            | 7,878 ms         | 9,489 ms         | pass   |
| Mean cost for each question     | not more than `baseline`     | USD 0.000877     | USD 0.000808     | pass   |

- **False refusals:** `t-single-04` is a retrieval miss, and `t-trap-06` is a disagreement of the correctness judge and the refusal judge (`docs/limits.md` §2). The target result stays "fail", because the targets use the judge labels.
- **Faithfulness:** below target. The citation limit of `docs/limits.md` §1 (cause A, D-new-fixedv1-03) makes this value lower than its true value; its size on test is not measured.
- **Latency:** p50 is 537 ms slower overall (single +1,804 ms, multi +3,778 ms), because the grounded answers are longer. The refusals are faster (unanswerable p50 1,328 ms against 6,662 ms).

### 7.2 Noise statement (D-new-fixedv1-02)

| Spread of the correct score on dev (3 runs at the same commit) | Low   | High  | Spread |
| ------------------------------------------------------------- | ----- | ----- | ------ |
| `baseline`, 15 questions (§2, handover 34)                      | 0.667 | 0.833 | 0.167  |
| `baseline`, 35 questions (§2.8)                                 | 0.768 | 0.804 | 0.036  |
| `fixed` (= `fix7`), 35 questions (§2.9)                         | 0.821 | 0.875 | 0.054  |
| `fixed`, 34 questions (§2.10)                                   | 0.852 | 0.907 | 0.055  |

- The test difference of the correct score (+0.121, 4 answer points of 33) is larger than each spread on the 34- and 35-question dev sets (0.036 to 0.055). It is smaller than the spread of the first 15-question baseline runs (0.167); that set was replaced by the 35-question set because of this spread (D-new-fixedv1-10). By the test of D-new-fixedv1-02 the result is "clear". The test spread itself is not measured: each version runs one time on test.
- **Changed labels:** the correctness label changes for 14 of the 33 answerable test questions: 10 are better (`t-single-13`, `t-trap-02`, `t-trap-06`, `t-trap-07`, `t-trap-08`, `t-trap-09`, `t-trap-10`, `t-multi-02`, `t-multi-06`, `t-multi-07`) and 4 are worse (`t-single-03`, `t-single-04`, `t-single-05`, `t-multi-04`). 6 of the 10 better answers are trap questions, where the region filter (fix2) applies. Each of the 7 unanswerable questions changes from `answered` or `hedged` to `refused` [run, `results/baseline/test/scores.jsonl`, `results/fixed/test/scores.jsonl`, 2026-12-07].
- The 4 worse answers are 3 answer points. 2 of them are the retrieval misses of the small `fix1` sections (`t-single-03`, `t-single-04`; Hit@4 section 31/33 against 32/33 for `baseline`). Each failure of `fixed` with its cause is in `docs/limits.md` §2.

## 8. The test-v2 runs: `baseline`, `fixed` and `fixed-v2` (card RAG 12.7)

Source: the one `test-v2` run of each version (card RAG 12.6, D-new-fixedv2-02, D-new-testv2-01): `results/baseline/test-v2/`, `results/fixed/test-v2/`, `results/fixed-v2/test-v2/`, all at `17e39d3` with `forced: false` (2026-12-08), and the comparisons of the three pairs, `results/compare/baseline_vs_fixed_test-v2.md`, `fixed_vs_fixed-v2_test-v2.md` and `baseline_vs_fixed-v2_test-v2.md` (`make compare`, no API call) [run, contributor's laptop, 2026-12-09]. `test-v2` has 40 new questions (33 answerable: 15 single, 10 trap, 8 multi; 7 unanswerable). The versions do not change after this section.

### 8.1 The targets of D-new-fixedv2-03

The targets were written before the runs (D-new-fixedv2-03). They do not change after them.

| Metric (test-v2)                      | Target          | `baseline`    | `fixed`       | `fixed-v2`    | `fixed-v2` result |
| ------------------------------------- | --------------- | ------------- | ------------- | ------------- | ----------------- |
| Correct score (33 answerable)         | 0.90 or more    | 0.712         | 0.848         | 0.758         | **fail**          |
| False refusals (33)                   | 1 or fewer      | 0/33          | 0/33          | 0/33          | pass              |
| Wrong-region answers (10 trap)        | 0               | 4/10          | 0/10          | 0/10          | pass              |
| Correct refusals (7 unanswerable)     | all             | 0/7           | 7/7           | 7/7           | pass              |
| Faithfulness                          | 0.85 or more    | 0.700         | 0.757         | 0.784         | **fail**          |
| First words p50 (runner, D-new-fixedv2-07 item C) | 1,500 ms or less | 4,142 ms     | 5,246 ms      | 1,516 ms      | **fail** (16 ms)  |
| Full answer p95                       | 4,000 ms or less | 10,052 ms    | 9,328 ms      | 4,079 ms      | **fail** (79 ms)  |
| Mean cost for each question           | USD 0.01 or less | USD 0.000909 | USD 0.000779  | USD 0.007701  | pass              |

- `fixed-v2` meets 4 of the 8 targets. `fixed` would meet 4 of them (false refusals, wrong region, refusals, cost).
- **Against `fixed`** (`results/compare/fixed_vs_fixed-v2_test-v2.md`): `fixed-v2` is faster (first words p50 −3,730 ms, full answer p95 −5,249 ms), has more supported citations (0.853 against 0.810) and a higher faithfulness (+0.028). It is less correct (−0.091, 3 answer points of 33), mostly in the trap group (0.550 against 0.800), and costs about 10 times more for each question.
- **The test of D-new-fixedv2-11 holds:** "`fixed-v2` has a lower correct score than `fixed`, or a faithfulness below 0.80" (0.758 against 0.848; 0.784). The owner decides what follows. The README shows both versions with these facts and names no best version (D-new-testv2-02).
- **The owner's decision (session 18, 2026-12-09):** a hand check of the failures finds 3 judge errors and 1 inconsistent label in `fixed-v2`, and none in `fixed` (`eval/judge-check.md` §"test-v2"). With the hand labels the correct score is 0.864 for `fixed-v2` and 0.848 for `fixed`. The demo shows `fixed-v2` (D-new-fixedv2-12). The numbers of this section stay the judge numbers.

### 8.2 Noise statement

| Correct score                              | Dev (mean of 3 runs, spread)      | test-v2 (one run) | Difference |
| ------------------------------------------ | --------------------------------- | ----------------- | ---------- |
| `fixed`, 34 dev questions (§2.10)          | 0.883 (0.852 to 0.907)            | 0.848             | −0.035     |
| `fixed-v2` = `fix10`, 34 dev questions (§2.12) | 0.950 (0.944 to 0.963)        | 0.758             | −0.192     |

- `fixed` on `test-v2` is in line with its dev runs: 0.004 below the low end of its dev spread, less than 1 answer of 33. The test of D-new-testv2-01 does not hold.
- `fixed-v2` on `test-v2` is 0.186 below the low end of its dev spread (about 6 answer points of 33), more than 3 times the dev spread of `fixed` (0.055). The difference of `fixed` and `fixed-v2` on `test-v2` (0.091) is larger than each dev spread. By the test of D-new-fixedv1-02 the result "`fixed-v2` is less correct than `fixed` on `test-v2`" is clear. The test spread itself is not measured: each version runs one time.
- A probable cause [unknown, not tested]: `fix9b` and `fix10` were selected on the same 34 dev questions with 6 paid runs; the test of D-new-fixedv2-09 already named that the dev gain can be partly noise. A second cause [unknown]: the answer model with no thinking writes the total before it calculates it (`v-trap-02`, `docs/limits.md` §4).
- **Changed labels** (`fixed` → `fixed-v2`, 33 answerable): 5 better (`v-single-08`, `v-single-10`, `v-multi-05`, `v-multi-07` partial → correct; `v-trap-08` wrong → partial) and 7 worse (`v-single-05`, `v-trap-01`, `v-trap-02`, `v-trap-10` correct → wrong; `v-single-07` correct → partial; `v-single-02`, `v-multi-04` partial → wrong) [run, `results/fixed/test-v2/scores.jsonl`, `results/fixed-v2/test-v2/scores.jsonl`, 2026-12-09]. Each failure of `fixed-v2` with its cause is in `docs/limits.md` §4.

### 8.3 The other tests of the decisions

| Decision | Test that can show it is wrong | Result on test-v2 |
| --- | --- | --- |
| D-new-fixedv2-05 | the run of `fixed` gives a gold answer that the page does not support | not found: no failure of `fixed` or `fixed-v2` has an unsupported gold answer as its cause |
| D-new-fixedv2-06 | more than 2 answerable questions miss their gold section because one page fills the top 8 (`fixed`) | does not hold: `fixed` Hit@4 section 33/33, so each gold section is also in the top 8 |
| D-new-fixedv2-10 | a question loses its gold section because a search line of another chunk matches its words | does not hold: `fixed-v2` section hit 33/33; `v-multi-04` misses one of its 2 gold sections (all gold sections 7/8, the same as `fixed`) |
| D-new-fixedv2-11 | `fixed-v2` has a lower correct score than `fixed`, or a faithfulness below 0.80 | **holds** (§8.1) |
| D-new-testv2-01 | the `fixed` score far below its dev spread | does not hold (§8.2) |
