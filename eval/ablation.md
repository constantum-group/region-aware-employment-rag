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

## 5. Proposal for `fixed` (card RAG 7.6; PROPOSED, the owner decides)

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

**d. The new dev runs (owner, paid, about USD 0.12 each).** `config/fix5.yaml` = `fix3a` + `prompt: grounded` (the `fixed` candidate of handover 33). `config/fix5-top8.yaml` = `fix5` + `top_k: 8`. Commands:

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
