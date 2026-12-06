# Known limits

Card RAG 8.2. These limits apply to each number in `results/comparison.md`, in the README and in the video.

Status: draft of 2026-12-05. Section 2 needs the test run of `fixed` (card RAG 8.1). The baseline test run (card RAG 6.2) is done. It gets each failure of the `fixed` test run, with its cause, after `make compare A=baseline B=fixed SET=test`.

## 1. Limits of the measurement

| Limit | What it means for a number | Source |
| ----- | -------------------------- | ------ |
| Small test set | The test set has 40 questions: 15 single, 10 trap, 8 multi and 7 unanswerable. In the trap group, one question changes a rate by 10 percentage points. A small difference is not a clear result. | `questions/test.jsonl` [run, count of the `kind` field, 2026-12-05], PLAN.md R-07 |
| Small dev set | The fixes were selected on 15 dev questions. One question changes a dev rate by about 7 percentage points. | `eval/ablation.md` §4 |
| Our own questions | The team wrote the questions and the gold answers. Another team can write questions that are more difficult or easier. The questions are public, so each reader can examine them. | `questions/` |
| The test set runs two times only | The test set runs one time for `baseline` and one time for `fixed` (R-08). No test result changes the pipeline. The test numbers have no second run, so their spread is not measured. | PLAN.md R-08, `eval/frozen.sha256` |
| Run-to-run spread | Three dev runs of the same baseline config with the same retrieval gave correctness 0.750, 0.667 and 0.833 (by the judge). A difference of this size can come from the model, not from a fix. The `fixed` version also runs 3 times on dev; `eval/ablation.md` gives both spreads (D-new-fixedv1-02). | `eval/error-analysis.md` §6, `eval/ablation.md` §2, `results/baseline/dev/superseded/` |
| Citations that repeat the question | The citation judge gets the claim and the passage, not the question. A claim that repeats a fact of the asker (a date, a shift length, a country) that is only in the question is scored "not supported", also when the answer is correct. In the fix4 dev run, 5 of the 21 unsupported citations had this cause, so the share of supported citations is lower than its true value. | `eval/ablation.md` §6 cause A, D-new-fixedv1-03 |
| LLM-judged metrics | Correctness, refusals and wrong-region answers come from an LLM judge. Faithfulness comes from Ragas with an LLM. A judge can be wrong. The judge agreed with the hand labels on 25 of 31 labels (81%) in a blind first pass, on the baseline dev run only. | `eval/judge-check.md`, D-new-judgecheck-01 |
| Wrong region on multi questions | The judge gives a region label only to trap questions. A multi question that gives the rule of the other region counts as a wrong answer, not as a wrong-region answer. | `eval/error-analysis.md` §4.1 |
| One labeller | One person made the hand labels and the error causes. There is no second labeller. | `eval/error-analysis.md` §6 |

## 2. Failures of the `fixed` version on the test set

Not available yet: the `fixed` test run (card RAG 8.1) is not done. After the run, this section lists each test question that failed, with the cause (the categories of `eval/error-analysis.md` §2). The pipeline does not change after this list (R-08).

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
