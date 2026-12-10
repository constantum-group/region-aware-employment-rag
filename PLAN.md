# PLAN: region-aware-employment-rag

Status: APPROVED. Date: 2026-11-27.

## 1. Goal
A document assistant over UK employment guidance, built two times: a realistic baseline, then a fixed version. The result is the measured difference between the two versions on a frozen test set.

## 2. Requirements

| ID | Requirement |
|---|---|
| R-01 | Each answer gives links to the passages that it uses. |
| R-02 | When the documents do not cover the question, the answer is exactly: "This isn't covered by these documents." |
| R-03 | The corpus is GOV.UK (Great Britain) and nidirect (Northern Ireland) employment guidance, under the Open Government Licence v3.0. |
| R-04 | The assistant gives the rule of the asker's region (GB or NI) when the rules differ. |
| R-05 | All models (embeddings, answers, judge) are external API models. No local language model. |
| R-06 | One interface, `answer(question, asker_region=None, version="fixed")`, serves all versions, the evaluation, and the app. |
| R-07 | The test set has 40 questions. It is frozen (committed, tagged, hash recorded) before any pipeline runs on it. |
| R-08 | The test set runs exactly two times: baseline one time, fixed one time. Only these two runs give published numbers. |
| R-09 | One command makes the before-and-after table, failures included, in `results/comparison.md`. |
| R-10 | Each number in the README and in the video agrees with `results/comparison.md`, or, for `test-v2` and `fixed-v2`, with `results/<version>/test-v2/` and `results/compare/*_test-v2.md`. Changed by the owner, 2026-12-10 (session 20): the video shows `fixed-v2` (D-new-fixedv2-12). |
| R-11 | The attribution statement "Contains public sector information licensed under the Open Government Licence v3.0." is in the README, `ATTRIBUTION.md`, and the app footer. |
| R-12 | Each dataset, library, and model allows commercial use. No AGPL, GPL, or non-commercial licence. The README records the licence, the source, and the date. |
| R-13 | The repository history has no secrets and no contact details. |
| R-14 | Each API call is cached and logged (tokens, cost, latency). The API key has a monthly spending limit. |
| R-15 | A local ask page shows the answer, the sources, the states, and a baseline/fixed toggle. There is no public live endpoint. |
| R-16 | The baseline is a realistic first build. We do not make it weaker to make the fix look better. |
| R-17 | The app streams the answer: the sources show after the retrieval, and the answer text shows while the model writes it. The stream route of the app retries a failed model API call after a connection error, HTTP 429 or HTTP 5xx; `POST /ask`, the eval and the command line do not retry (RULES.md §7). `answer()` (R-06) does not change; the app uses `answer_stream()` with the same steps and the same result. Added by the owner, 2026-12-06 (card RAG 9.5, D-new-app-07). |
| R-18 | A second fixed version `fixed-v2` makes the answers faster and more precise (D-new-fixedv2-01), with the targets of D-new-fixedv2-03. It is measured on a second frozen test set `test-v2` of 40 new questions, frozen before any tuning of `fixed-v2`. `baseline`, `fixed` and `fixed-v2` each run exactly one time on `test-v2` (D-new-fixedv2-02). R-08 does not change for the first test set. Added by the owner, 2026-12-06 (card RAG 12.1). Changed by the owner, 2026-12-07 (D-new-fixedv2-07): the grounded answer of `fix9` has no `refused` field; the eval runner gets each answer through `answer_stream()` (R-17: the same steps and the same result as `answer()`, no retry) and measures the time to the first words; the app builds each version one time; `fix10` (contextual chunks for the retrieval) is a candidate step; the final selection of `fixed-v2` is card RAG 12.8. |
| R-19 | The public output is the video and a public showcase repository: the README, an architecture diagram, the evaluation method and the full results tables with the failures. The source code, the prompts and the configuration are not public. `make showcase OUT=<folder> [VIDEO=<link>]` writes the showcase from the result files (R-10), with no email address and no telephone number (R-13). Added by the owner, 2026-12-11 (session 20; company decision 0051 option 2, D-new-showcase-01). Publication waits for company decision 0051. |

## 3. MVP (walking skeleton)
The thinnest end-to-end path, before the full corpus and the full question sets:

1. Fetch and parse a small number of GB and NI pages.
2. Baseline chunks → embeddings → vector top-4 → simple prompt → `answer()`.
3. `make ask` returns an answer with sources.
4. `make eval VERSION=baseline SET=dev` scores a small number of development questions and writes a table.

After the MVP, the full corpus and the question sets come in. Then the fixes. The development-set numbers identify the weakest link. Each fix is measured alone (ablation).

## 4. Milestones

| # | Milestone | Ends with |
|---|---|---|
| 1 | Setup | Skeleton, config, settings loader, capped API key, green CI; provider, models, and code licence decided |
| 2 | Documents | `data/topics.csv` with the GB/NI differences; go/no-go: 10 or more topics differ; tag `corpus-v1` |
| 3 | Questions | 15 development and 40 test questions, 10 spot-checked; tag `test-set-frozen` |
| 4 | Baseline | Libraries chosen with licences; `answer()` and CLI; call logging; `docs/interface.md` |
| 5 | Evaluation | `make eval` works on the development set; judge check recorded |
| 6 | Baseline runs | Baseline test run committed (tag `baseline-v1`); error analysis on the development set |
| 7 | Fixes | Ablation table; tag `fixed-v1` |
| 8 | Final run | `results/comparison.md`, `docs/limits.md` |
| 9 | App | Local ask page; `make app` (can start after milestone 4 writes `docs/interface.md`) |
| 10 | Testing and README | Acceptance criteria pass; fresh-clone run; README complete |
| 11 | Fixed version 2 (R-18) | `test-v2` frozen; `fixed-v2` selected on dev; the three `test-v2` runs committed; tag `fixed-v2` |
| 12 | Showcase (R-19) | `make showcase` writes the showcase; the video; the showcase repository public after company decision 0051 |

Order: 3 and 4 can run at the same time. 9 can run at the same time as 5 to 8. No run on the test set before the tag `test-set-frozen`.

## 5. Acceptance criteria
1. One command makes the results table.
2. The test set is committed before any tuning.
3. Each number in the README and in the video agrees with the final test run.
4. The Open Government Licence attribution statement is present.
5. The repository history has no secrets.

## 6. Go/no-go
If fewer than 10 employment topics differ between GB and NI, the work stops after milestone 2. The owner decides the next step.

## 7. Not in scope
- A public live endpoint.
- Local language models.
- GOV.UK or nidirect logos or images, and any text that suggests endorsement by a government.

## 8. Open questions for this plan
- Q-01: API provider and models (milestone 1). Research is next.
- Q-02: code licence, MIT or Apache-2.0 (milestone 1). `main` has no `LICENSE` file yet.

Approval: owner, 2026-11-27.
