# Judge check by hand (card RAG 5.9)

**Result.** The project target is 80% agreement or more between the judge labels and the hand labels.
- Blind first pass: 25 of 31 judge labels agree (81%).
- After the review of each difference: 29 of 31 agree (94%).
- No judge prompt changed.
- Faithfulness (`gpt-6.1-terra`): 17 of 26 statement verdicts agree in the blind pass, and 26 of 26 after the review. See "Faithfulness".

These hand labels check the judge. They do not give a metric value (D-new-eval-04). `eval/judge-check-labels.jsonl` holds each hand label and each judge label.

## What was checked

- Run: the baseline dev run of commit `cbefa6f` (`results/baseline/dev/`), 15 questions. The judge labels are in `results/baseline/dev/scores.jsonl`.
- Judge labels (ARCHITECTURE.md §2.19):
  - correctness (`correct`, `partial`, `wrong`): the 12 answerable answers;
  - refusal (`refused`, `hedged`, `answered`): the 15 answers;
  - region (`wrong_region`, `right_region`, `no_rule`): the 4 trap answers.
- Faithfulness verdicts (ARCHITECTURE.md §2.20): 30 statements, labelled `yes` (the passages state it) or `no`.
- The card asks for 10 answers. The owner labelled the 12 answerable answers. Two of them had an earlier label to check (d-multi-02, d-single-03). With 12 of 12, no sample is necessary.
- The faithfulness statements and verdicts come from the committed score. A script read them from the cache with no API call.
  - The score has 219 statements. The comparison of 2026-12-03 had 214 statements, because `gpt-6-luna` made its statements.
  - Sample, seed 20261204: 2 statements of each of the 12 answers, then 6 more statements at random.

## Method

1. The owner labelled each item on a review page. The page showed the question, the answer and the 4 sources. It also showed the gold answer, and for a trap question the rule of the other region.
2. The page showed no judge label and no judge reason. It gave the label definitions of the judge. The owner could select "unsure". An unsure label does not count.
3. The agent compared the labels. It showed each difference with the judge reason and the source text.
4. The owner kept or changed each hand label.

The first pass is blind. The review is not blind, because the owner saw the judge reasons. For this reason, this file gives the two numbers.

## Results

| Check | Labels | Blind first pass | After review |
|---|---:|---:|---:|
| Correctness | 12 | 8 (67%) | 11 (92%) |
| Refusal | 15 | 14 (93%) | 15 (100%) |
| Region | 4 | 3 (75%) | 3 (75%) |
| **Judge labels, total** | **31** | **25 (81%)** | **29 (94%)** |
| Faithfulness (`gpt-6.1-terra`) | 26 (4 unsure) | 17 (65%) | 26 (100%) |

The target applies to the total of the judge labels (owner, 2026-12-04). Correctness (blind) and region are below 80% when you count them alone.

## Differences

### Correctness, refusal and region

| Question | Check | Hand (first) | Judge | Hand (after review) | Cause |
|---|---|---|---|---|---|
| d-trap-01 | correctness | correct | wrong | correct | **Judge error.** The judge read the last point of the answer as a contradiction. That point is about a different case (opt in, then opt out again). The main answer agrees with the gold answer. |
| d-trap-02 | correctness | correct | partial | partial | The answer gives the NI rule, the 2 weeks and the 56 weeks. It does not give the option of 1 week. It does not say "yes" clearly. |
| d-trap-02 | refusal | answered | hedged | hedged | The answer says that the text does not give the NI rules. Then it answers. This is the definition of `hedged`. |
| d-trap-02 | region | right_region | wrong_region | right_region | **Judge error.** The judge said that "a miscarriage before 24 weeks qualifies" is the GB rule. It is the NI rule. The prompt said that the GB page does not include a miscarriage. |
| d-multi-02 | correctness | correct | wrong | wrong | The asker is in NI. The answer permits 1 month of notice. Only the GOV.UK page gives that rule. The nidirect page gives three months. The gold answer is correct. |
| d-multi-03 | correctness | correct | wrong | wrong | The asker is in GB. The answer says that pay starts on the first day of employment. That is the NI rule. The gold answer: no pay after 6 weeks of employment. |

Effect of the two judge errors on the baseline dev table:
- Correctness mean: the judge gives 0.667. The hand labels give 0.750 (d-trap-01).
- Wrong-region rate: the judge gives 1 of 4. The hand labels give 0 of 4 (d-trap-02).

### Faithfulness

Ragas gives a verdict against the passages only. The question is not part of the context. The first review page said "a place from the question is context". Because of this rule, the owner counted facts of the question as support (statements 1, 4, 8, 29, 30). In the review, the owner labelled them again with the Ragas definition.

| Statement | Question | Hand (first) | `gpt-6.1-terra` | Hand (after review) | Cause |
|---:|---|---|---|---|---|
| 1 | d-single-01 | yes | no | no | The statement uses the shift length of the question. |
| 4 | d-single-02 | yes | no | no | The statement uses the date of the question. |
| 7 | d-single-03 | yes | no | no | The passage gives "one week for each complete year" only after two years. The statement does not give this condition. |
| 8 | d-single-04 | yes | no | no | The statement uses a fact of the question (the mother lived with the employee). |
| 10 | d-single-05 | no | yes | yes | The passage: "Normally your employment contract will set out a longer notice period". |
| 11 | d-single-05 | yes | no | no | No passage gives "email or letter" or "keep a copy". |
| 28 | d-multi-02 | no | yes | yes | The GOV.UK passage gives this rule for employers in NI. |
| 29 | d-multi-03 | yes | no | no | The passages do not give the facts of this employee. |
| 30 | d-multi-03 | yes | no | no | The same cause as statement 29. |

Unsure (not counted): statements 3, 14, 15 and 20.

**D-new-metrics-07.** Its test: the hand labels agree with `gpt-6.1-terra` on fewer than 80% of the checked verdicts.
- After the review: 26 of 26. The test does not show that the choice is wrong.
- Blind: 17 of 26 (65%). This number fails the test.
- The pass depends on the reviewed labels. The owner accepted the review on 2026-12-04. 5 of the 9 blind differences come from the rule of the review page.

On this sample, `gpt-6.1-terra` was the stricter labeller. It refused facts of the question and statements without a condition of the passage. The comparison of 2026-12-03 found the opposite: 4 statements of general advice that it accepted (ARCHITECTURE.md §2.20, "Limits"). The two samples are different.

## Prompt changes

None.
- The total agreement is 80% or more in the two passes.
- The region judge made one error in 4 labels. That is not sufficient to change a prompt on the development set.
- A prompt change makes a new paid score.
- The region labels of the fixed version will show if the error occurs again.

## Limits

- One person labelled. The review step is not blind.
- The groups are small: 4 region labels and 3 unanswerable answers. One label changes the region agreement by 25 points.
- The labels apply to one baseline dev run. The answers change between runs (D-new-setup-10).
- The faithfulness sample is 30 of 219 statements. 4 are unsure.
- Only the baseline version was checked.

## test-v2: hand check of the failures of `fixed` and `fixed-v2` (session 18, 2026-12-09)

**Result.** 4 of the 10 non-correct labels of `fixed-v2` change; none of the 9 of `fixed` changes (D-new-judgecheck-02).

| Version | Judge labels (correct / partial / wrong) | Correct score (judge) | With the hand labels | Correct score (hand labels) |
| --- | --- | ---: | --- | ---: |
| `fixed` | 24 / 8 / 1 | 0.848 | 24 / 8 / 1 | 0.848 |
| `fixed-v2` | 23 / 4 / 6 | 0.758 | 26 / 5 / 2 | 0.864 |

On the trap questions, `fixed-v2` goes from 0.550 (4 / 3 / 3) to 0.750 (6 / 3 / 1); `fixed` stays 0.800. These hand labels check the judge. The published numbers stay the judge numbers (D-new-eval-04).

### Method
- Run: the one `test-v2` run of each version (`results/fixed/test-v2/`, `results/fixed-v2/test-v2/`, commit `17e39d3`).
- Checked: each answerable answer that the judge did not label `correct` (9 of `fixed`, 10 of `fixed-v2`). The `correct` labels were not checked.
- The agent read each answer with the question, the gold answer, the judge reason and the text of the cited source, and proposed a label. The owner accepted each proposal. Not blind.

### Changed labels (`fixed-v2`)

| Question | Judge | Hand | Cause |
| --- | --- | --- | --- |
| `v-single-02` | wrong | correct | **Judge error.** The answer gives the gold answer (a maximum of 8 days; the contract says how many days). Then it gives the cases in which the whole leave carries over, from its cited GOV.UK source [4]. These cases do not contradict the gold answer; the judge read them as a contradiction. |
| `v-trap-01` | wrong | correct | **Judge error.** "Within 52 weeks of the baby's birth, or of the due date if the baby is early" is the text of its cited GOV.UK source [1]. The same error as `t-trap-04` on the first test set (`docs/limits.md` §2). |
| `v-trap-10` | wrong | correct | **Judge error.** The answer gives the 28 days and the 14 days of the gold answer, and adds from its cited nidirect source [3] that the 28 days start when an absent decision maker returns. |
| `v-multi-04` | wrong | partial | **Inconsistent label.** The answer calculates the 7 days and says that the sources do not say whether the employer must pay for untaken leave. `fixed` gives the same answer and has the label `partial`. |

### Labels that stay
- `fixed-v2`: `v-single-05` (wrong: a condition that is not in the sources), `v-trap-02` (wrong: the first sentence gives £9,000), `v-single-07`, `v-trap-07`, `v-trap-08`, `v-trap-11` (partial: an omitted or hedged part of the gold answer).
- `fixed`: `v-trap-08` (wrong: "you may be able to take paternity leave" after 2 months of service), and 8 partial labels (`v-single-02`, `v-single-08`, `v-single-10`, `v-trap-07`, `v-trap-11`, `v-multi-04`, `v-multi-05`, `v-multi-07`): each omits a part of the gold answer.

### Limits of this check
- One labeller (the agent's proposal, accepted by the owner); not blind.
- Only the non-correct labels were checked, so the check can only raise a score. A check of the `correct` labels is the test of D-new-fixedv2-12.
- No judge prompt changed: `test-v2` is spent.
