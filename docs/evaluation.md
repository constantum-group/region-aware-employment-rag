# How it was evaluated

The aim: numbers that a client can trust, not numbers that only look good on the questions we tuned on.

## The questions

| Set | Questions | Use |
| --- | ---: | --- |
| Development | 34 | Each change was tried and selected on these questions only. |
| `test` | 40 | Frozen before any version ran on it. One run of the baseline and one run of the first fixed version (`fixed`). |
| `test-v2` | 40 new questions | Frozen before the second fixed version (`fixed-v2`) was tuned. One run of each of the three versions. |

Each question has a gold answer and a gold source (the page section that answers it), written from the guidance. Each test set has four kinds:

| Kind | Questions in each test set | What it tests |
| --- | ---: | --- |
| Single page | 15 | The answer is in one section. |
| Trap | 10 | The rule differs between Great Britain and Northern Ireland, and the asker is in one of them. |
| Multi page | 8 | The answer needs two or more sections. |
| Not covered | 7 | The documents don't answer it. The right answer is "This isn't covered by these documents." |

Ten questions of the first test set were checked against the source pages before its freeze. The question files and their hashes were committed before the first run, and the runner refuses a changed test file. No test answer was used to change a version.

The questions are in [`questions/`](../questions/).

## What was measured

| Metric | How |
| --- | --- |
| Correctness | An LLM judge compares each answer with the gold answer: correct 1, partial 0.5, wrong 0. |
| Wrong region | On trap questions: does the answer give the rule of the other region? |
| Refusals | Not-covered questions: refused, hedged or answered. Answerable questions: a refusal there is a false refusal. |
| Citations | Does each answer link to its sources? Does each cited source support its claim (judge)? |
| Faithfulness | Ragas: the share of the answer's claims that its sources support. |
| Retrieval hit | Is the gold section among the passages that the model got? |
| Cost and time | Logged for each API call: tokens, cost, time to the first words and to the full answer. |

## The judge

The judge is an LLM from a different model family from the answer models (OpenAI `gpt-6-luna`; the answers come from Anthropic Claude). An LLM judge makes errors, so it was checked by hand two times:

- On a development run: 29 of 31 judge labels agreed with the hand labels after review (94%).
- On `test-v2`: each answer of the fixed versions that the judge did not mark correct. 3 answers of `fixed-v2` marked wrong were correct: each adds a true detail from its cited source, and the judge read it as a contradiction. The published numbers keep the judge labels; the hand-checked score is given beside them.

[`eval/judge-check.md`](../eval/judge-check.md) gives each label and each difference.

## What the numbers can and can't show

- **Small sets.** 40 questions for each test set, 7 to 15 for each kind, so one answer moves a rate by several points.
- **Run to run.** The same version gives slightly different answers on two runs. Each test set ran one time for each version, so the spread is measured on the development questions ([`eval/ablation.md`](../eval/ablation.md)).
- **New questions are harder.** `fixed-v2` scored 0.950 on the development questions and 0.758 (judge) on the new `test-v2` questions. That is why the published numbers come only from frozen test questions.
- **The team wrote the questions.** They are in this repository, so anyone can read them.

[`docs/limits.md`](limits.md) gives every limit and each failed answer with its cause.

## Where each number comes from

| File | Content |
| --- | --- |
| [`results/compare/baseline_vs_fixed-v2_test-v2.md`](../results/compare/baseline_vs_fixed-v2_test-v2.md) | Baseline against `fixed-v2` on `test-v2`, each metric for each kind of question |
| [`results/compare/baseline_vs_fixed_test-v2.md`](../results/compare/baseline_vs_fixed_test-v2.md), [`results/compare/fixed_vs_fixed-v2_test-v2.md`](../results/compare/fixed_vs_fixed-v2_test-v2.md) | The other two pairs on `test-v2` |
| [`results/comparison.md`](../results/comparison.md) | Baseline against `fixed` on `test` |
| `results/<version>/<set>/scores.jsonl` and `table.md` | Each question with its label, for each version and set |
| [`docs/limits.md`](limits.md) §2 and §4 | Each failed answer of the fixed version on `test` and `test-v2`, with its cause |

`make compare A=<a> B=<b> SET=<set>` makes each comparison file from the saved answers and scores. No number in them is typed by hand.
