# Known limits

Card RAG 8.2. These limits apply to each number in `results/comparison.md`, in the README and in the video.

Status: 2026-12-07. Both test runs are done (`baseline`: card RAG 6.2; `fixed`: card RAG 8.1), and `results/comparison.md` is written (card RAG 8.2).

## 1. Limits of the measurement

| Limit | What it means for a number | Source |
| ----- | -------------------------- | ------ |
| Small test set | The test set has 40 questions: 15 single, 10 trap, 8 multi and 7 unanswerable. In the trap group, one question changes a rate by 10 percentage points. A small difference is not a clear result. | `questions/test.jsonl` [run, count of the `kind` field, 2026-12-05], PLAN.md R-07 |
| Small dev set | The first fixes were selected on 15 dev questions, where one question changes a rate by about 7 percentage points. `fixed` was selected on 35 dev questions (about 3 percentage points for each question). | `eval/ablation.md` §4, §2.8, §2.9 |
| Our own questions | The team wrote the questions and the gold answers. Another team can write questions that are more difficult or easier. The questions are public, so each reader can examine them. | `questions/` |
| The test set runs two times only | The test set runs one time for `baseline` and one time for `fixed` (R-08). No test result changes the pipeline. The test numbers have no second run, so their spread is not measured. | PLAN.md R-08, `eval/frozen.sha256` |
| Run-to-run spread | Three dev runs of the same baseline config with the same retrieval gave correctness 0.750, 0.667 and 0.833 (by the judge). A difference of this size can come from the model, not from a fix. The `fixed` version also runs 3 times on dev; `eval/ablation.md` gives both spreads (D-new-fixedv1-02). | `eval/error-analysis.md` §6, `eval/ablation.md` §2, `results/baseline/dev/superseded/` |
| Citations that repeat the question | The citation judge gets the claim and the passage, not the question. A claim that repeats a fact of the asker (a date, a shift length, a country) that is only in the question is scored "not supported", also when the answer is correct. In the fix4 dev run, 5 of the 21 unsupported citations had this cause, so the share of supported citations is lower than its true value. | `eval/ablation.md` §6 cause A, D-new-fixedv1-03 |
| LLM-judged metrics | Correctness, refusals and wrong-region answers come from an LLM judge. Faithfulness comes from Ragas with an LLM. A judge can be wrong. The judge agreed with the hand labels on 25 of 31 labels (81%) in a blind first pass, on the baseline dev run only. | `eval/judge-check.md`, D-new-judgecheck-01 |
| Wrong region on multi questions | The judge gives a region label only to trap questions. A multi question that gives the rule of the other region counts as a wrong answer, not as a wrong-region answer. | `eval/error-analysis.md` §4.1 |
| One labeller | One person made the hand labels and the error causes. There is no second labeller. | `eval/error-analysis.md` §6 |

## 2. Failures of the `fixed` version on the test set

The one test run of `fixed` (tag `fixed-v1`, 2026-12-06). A failed answer and its cause follow the method of `eval/error-analysis.md` §2: the cause is the first pipeline step that went wrong (retrieval, the context, the answer model). The labels are the judge labels; no hand label exists for the test set [run, `results/fixed/test/scores.jsonl` and `outputs.jsonl`, 2026-12-07]. The pipeline does not change after this list (R-08).

| Question       | Kind   | Judge label | Cause | Evidence |
| -------------- | ------ | ----------- | ----- | -------- |
| `t-single-03`  | single | wrong       | Retrieval: the gold section is not in the top 8 | The answer gives the 52 weeks of Maternity Leave, but says that the sources do not name its two parts (Ordinary and Additional Maternity Leave). Section hit: no. |
| `t-single-04`  | single | wrong; false refusal | Retrieval: the gold section is not in the top 8 | The answer refuses to give the GB minimum wage rate. Section hit: no. The baseline found the section with its larger chunks. |
| `t-single-05`  | single | partial     | Answer model: incomplete answer | It gives the 7 days and the 3 months of notice, but not that the worker can cancel the opt-out at any time. The gold section is in the top 8. |
| `t-trap-04`    | trap   | wrong       | Judge error (probable) | The answer says that the leave "must end within 52 weeks of the baby's birth (or the due date if the baby is early)". This is the text of its cited GOV.UK source [1]. The judge reads it as a contradiction of the gold answer. The baseline also got `wrong` on this question. |
| `t-trap-06`    | trap   | correct; false refusal | Judge disagreement | The correctness judge gives `correct`; the refusal judge gives `refused`. The answer says that the NI sources give no legal right to a week of carer's leave, which is the gold answer. |
| `t-trap-07`    | trap   | partial     | Answer model: incomplete answer | It gives the 26 weeks of NI flexible working, but not the rule of one request in 12 months. |
| `t-multi-04`   | multi  | partial     | Answer model: incomplete answer | It leaves out that no evidence of the care needs is necessary. |
| `t-multi-07`   | multi  | partial     | Answer model: incomplete answer | It leaves out that the employer confirms the leave and its end date within 28 days. |
| `t-multi-08`   | multi  | partial     | Answer model: incomplete answer | It leaves out that the care must be shared from the birth of the child. |

- Each unanswerable question is refused (7/7), and no trap answer gives the rule of the wrong region (0/10).
- Incomplete answers are the largest cause (5 of 9). `fix7` added a rule for complete answers (`eval/ablation.md` §2.9); it did not remove this cause.
- The 2 retrieval misses come from the small section chunks of `fix1` (mean 149 tokens).
- 2 of the 9 failures are probably judge errors (`t-trap-04`, `t-trap-06`). Their labels stay in the numbers, because the targets use the judge labels and no test label changes after the run. A hand check of the test answers was not done.

## 3. Limits of the assistant

| Limit | Description |
| ----- | ----------- |
| Guidance, not company policy | The documents are public UK employment guidance. They stand in for the policies of a company. They are not legal advice. |
| Snapshot date | The pages were fetched on 2026-11-29 (`corpus-v1`). A rule that changed after this date is not in the answers. |
| Two regions only | The assistant knows Great Britain (GOV.UK) and Northern Ireland (nidirect). It does not know other countries. The corpus does not separate England, Wales and Scotland. |
| English only | The documents and the questions are in English. No other language was tested. |
| Region from the question | When the asker gives no region, the region comes from a place name in the question (fix2, D-new-fixes-03). A place that is not in the list, or a question that names both regions, gets no region filter. |
| External models | Each answer needs the API of two providers (OpenAI for the embeddings, Anthropic for the answers). The answers can change when a provider changes a model. |
| Cost and time | Each answer has a cost and a latency. The values for each version are in `results/comparison.md`. |
