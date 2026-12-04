# Baseline on the dev set: sanity check

Card RAG 6.1. Source data: `results/baseline/dev/outputs.jsonl` (baseline run on the dev set by the owner, handover 27, 2026-12-03). This file has no judge labels and no scores (D-new-eval-04).

## 1. Result

| Check                                            | Result                                                           |
| ------------------------------------------------ | ---------------------------------------------------------------- |
| Answers in the run                               | 15 of 15                                                         |
| `check_result` (contract §2.2) on each result    | 15 pass, 0 errors                                                |
| Empty answer or empty source text                | 0                                                                |
| Number of sources for each answer                | 4 for each answer (`top_k` = 4)                                  |
| `refused`                                        | 0 of 15 (the baseline has no refusal instruction, R-16)          |
| `cited`                                          | empty for each answer (the baseline has no citations, §2.16)     |
| Total cost                                       | USD 0.013225                                                     |
| Cost for each question                           | mean USD 0.000882, minimum USD 0.000557, maximum USD 0.001319     |
| Tokens for each question                         | mean 5,177, maximum 7,459                                         |
| Latency                                          | p50 5,625 ms, maximum 7,729 ms                                   |

[run] `check_result` and the counts were calculated from the run file, 2026-12-04.

No pipeline bug was found. The pipeline code does not need a change before the test run (card RAG 6.2).

## 2. Expected cost range

The range comes from the prices in `config/prices.yaml` (checked 2026-12-02) and the baseline settings in `config/baseline.yaml`:

| Part                  | Tokens                                                    | Price                          | Cost (USD)        |
| --------------------- | --------------------------------------------------------- | ------------------------------ | ----------------- |
| Answer input          | at most about 4,100 (4 chunks of at most 1,000 tokens, the question, the prompt) | 0.10 for each 1M input tokens  | at most 0.00041   |
| Answer output         | at most 4,096 (`answer_max_tokens`)                       | 0.50 for each 1M output tokens | at most 0.00205   |
| Question embedding    | about 40                                                  | 0.02 for each 1M tokens        | less than 0.000001 |

The maximum cost for each question is about USD 0.0025. The measured maximum, USD 0.001319, is in this range. The test set has 40 questions, so the baseline test run (card RAG 6.2) costs less than about USD 0.10 for the answers, plus the judge calls.

## 3. Read of the outputs

Each of the 15 answers was read for a pipeline bug: a wrong source list, a broken text, a missing key or a wrong type. None was found. The quality of the answers is the subject of the error analysis (card RAG 6.3). That file goes to the owner after the RAG 5.9 hand labels are complete (D-new-eval-04).

## 4. Not done in this card

- The dev table (`make eval VERSION=baseline SET=dev`) needs card RAG 5.8 (`make eval`, the owner's branch `feat/eval-metrics-2`). The owner runs it after the merge. The "Done when" item of this card is complete when the table has no crash and no empty field.
