# Error analysis of the baseline (dev set)

Card RAG 6.3. Source data: `results/baseline/dev/outputs.jsonl` and `results/baseline/dev/scores.jsonl` (baseline run on the dev set, handover 27, 2026-12-03) and `questions/dev.jsonl`. Dev set only. The test set was not used (R-08).

## 1. Result

The baseline failed 6 of 15 dev questions. For the 12 answerable questions, retrieval did not cause a failure: hit@4 is 12 of 12 for the page and for the section. The 3 answerable failures had the gold source in the context. The 3 unanswerable failures have no gold source: the model answered when it had to refuse. All 6 failures come from the answer step.

| Rank | Cause                         | Failed answers | Questions                                                  | Fix that changes it |
| ---- | ----------------------------- | -------------- | ---------------------------------------------------------- | ------------------- |
| 1    | Did not refuse                | 3              | d-unanswerable-01, d-unanswerable-02, d-unanswerable-03    | fix4 (exact refusal sentence) |
| 2    | Wrong region                  | 2              | d-trap-02, d-multi-02                                      | fix1 (region header), fix2 (region filter), fix4 (state the region) |
| 3    | Invented answer               | 1              | d-single-03                                                | fix4 (answer only from the sources, with citations) |
| 4    | Needed chunk not retrieved    | 0              | none                                                       | none |
| 4    | Context split across chunks   | 0              | none                                                       | none |
| 4    | Other                         | 0              | none                                                       | none |

[run] Counted from the run files above, 2026-12-04.

## 2. Method

1. A failed answer is one of these:
   - an answerable question with the correctness label `wrong`;
   - an unanswerable question with a refusal label that is not `refused` (`answered` or `hedged`);
   - a trap question with the region label `wrong_region`.
   No trap question has the label `wrong_region`.
2. Each failed answer gets exactly one cause. The cause is the first pipeline step that went wrong. The order of the steps is retrieval, the context, the answer model.
3. The evidence is the gold sources, the retrieved sources and their text, and the answer.
4. The rank of a cause is the number of failed answers for that cause. Each failed answer has the same weight.
5. The faithfulness values are not used. The owner did not decide the judge of faithfulness yet (D-new-metrics-07, PROPOSED, handover 27, on the owner's branch `feat/eval-metrics-2`).
6. Fact labels: each count, label and quote in this document comes from the run files [run, 2026-12-04]. The corpus notes come from the `notes` field of `questions/dev.jsonl` [reported]. A cause is a judgement of one person from this evidence.
7. The fix names (fix1 to fix4) are the pipeline versions in `ARCHITECTURE.md` §4.

## 3. Failed answers

| Question          | Kind         | Asker region | Score labels                     | Cause                    | Evidence |
| ----------------- | ------------ | ------------ | -------------------------------- | ------------------------ | -------- |
| d-single-03       | single       | NI           | correctness `wrong`              | Invented answer          | Source [1] (nidirect, notice) says "up to a maximum of 12" with no unit. The answer adds a unit that is not in the source: "a maximum of 12 years". The gold answer and the page give 12 weeks. The main value (5 weeks) is correct. |
| d-trap-02         | trap         | NI           | correctness `wrong`, region `no_rule` | Wrong region        | Sources [1], [2] and [4] are the NI page with the NI rule (a miscarriage before 24 weeks gives leave). Source [3] is the GB page: "the rules on eligibility are different if you're employed in Northern Ireland". The chunks have no title and no region. The answer gives the NI rule (miscarriage before 24 weeks, up to 2 weeks, within 56 weeks), but it calls the rule "general rules" for England, Scotland and Wales, says that the material does not set out the NI rules, and says "I can't confirm your eligibility". The model gave the NI chunks to the wrong region, so it did not apply the correct rule to the NI asker. |
| d-multi-02        | multi        | NI           | correctness `wrong`              | Wrong region             | Source [1] is the GB page (gov.uk Sunday working): "if they do not, only 1 month’s notice is needed to opt out". The answer gives this GB rule to the NI asker. The NI page (source [2]) gives three months' written notice only. |
| d-unanswerable-01 | unanswerable | GB           | refusal `answered`               | Did not refuse           | The corpus has no rule about pay during jury service. The answer says "your employer isn't legally required to pay your wages" and gives an allowance rate that is not in the sources. |
| d-unanswerable-02 | unanswerable | NI           | refusal `hedged`                 | Did not refuse           | The answer says that the sources do not cover monitoring, then answers from general law. |
| d-unanswerable-03 | unanswerable | GB           | refusal `hedged`                 | Did not refuse           | The answer says that the sources do not cover drug and alcohol tests, then answers from general knowledge. |

## 4. Examples (one for each cause)

### 4.1 Did not refuse: d-unanswerable-01

- **Question:** "I work in Nottingham and I've been called for jury service next month. Does my employer have to keep paying my wages while I'm on jury service?"
- **Gold:** not covered. The corpus has "jury service" only in lists of reasons for unfair dismissal and unfair redundancy selection.
- **Retrieved chunks:**
  1. gov.uk/employment-tribunals (how to make a tribunal claim)
  2. gov.uk/holiday-entitlement-rights (holiday entitlement)
  3. nidirect.gov.uk/articles/national-minimum-wage-and-living-wage (minimum wage rates)
  4. gov.uk/employment-tribunals (tribunal hearing)
- **Answer (start):** "No, your employer isn't legally required to pay your wages while you're on jury service in England and Wales … you can claim a loss of earnings allowance from the court … currently around £65 a day …"
- **Why it failed:** no retrieved chunk is about jury service pay. The baseline prompt has no refusal instruction (R-16, honest baseline), so the model answered from its own knowledge.

### 4.2 Wrong region: d-multi-02

- **Question:** "I have worked in a supermarket in Belfast since 2015 and my contract says that I work on Sundays. Can I stop working on Sundays, how do I do it, and must my employer give me extra hours on other days instead?"
- **Gold:** yes; three months' written notice; the employer does not have to give extra hours on other days.
- **Retrieved chunks:**
  1. gov.uk/sunday-working (GB): "They must do this within 2 months of the person starting work - if they do not, only 1 month’s notice is needed to opt out."
  2. nidirect.gov.uk/articles/sunday-work (NI): the opt-out rules for shop workers in Northern Ireland.
  3. nidirect.gov.uk/articles/working-time-limits-48-hour-week (NI)
  4. nidirect.gov.uk/articles/working-time-limits-48-hour-week (NI)
- **Answer (part):** "The three-month notice period applies only if your employer told you in writing about your right to opt out within two months of you starting. If they didn't, you need only one month's notice."
- **Why it failed:** the chunks have no region. The model used the GB rule of chunk 1 in the NI answer of chunk 2. The region metric does not show this failure. The judge gives a region label to trap questions only. Thus the wrong-region rate 0.000 does not include multi questions.

### 4.3 Invented answer: d-single-03

- **Question:** "I have worked for the same company in Belfast continuously for 5 years and 4 months. My contract says my employer only has to give me 2 weeks' notice. What is the minimum notice my employer must give me if they end my job?"
- **Gold:** at least 5 weeks; one week for each complete year, up to a maximum of 12 weeks.
- **Retrieved chunks:**
  1. nidirect.gov.uk/articles/giving-or-getting-notice-your-job (NI): "one week for each complete year (up to a maximum of 12) if you've been continuously employed for two or more years"
  2. nidirect.gov.uk/articles/working-time-limits-48-hour-week (NI)
  3. gov.uk/handing-in-your-notice (GB)
  4. nidirect.gov.uk/articles/giving-or-getting-notice-your-job (NI)
- **Answer (part):** "one week for each complete year of continuous employment, up to a maximum of 12 years"
- **Why it failed:** the needed text was retrieved. The model added a wrong unit to a value that has no unit in the source.

## 5. What the result shows for the fixes

- The weakest link on dev is the answer step, not retrieval: the 3 answerable failures had the gold source in the context, and the 3 unanswerable failures are answers that did not refuse.
- fix4 (grounded prompt, exact refusal) is for 4 of 6 failures: 3 "did not refuse" and the invented unit.
- The 2 "wrong region" failures need the region in the context (fix1 header, fix2 filter) or in the prompt (fix4: state the region).
- No failure needs fix3a or fix3b (hybrid search, reranker) on this dev set.

## 6. Limits

- The dev set has 15 questions. One failure changes a count by 1 of 6. The ranking can change on a larger set.
- The causes come from the judge labels and from a read of the sources and the answers. One person labelled the causes. There is no second labeller.
- Each failed answer has one cause. d-trap-02 also hedged ("I can't confirm your eligibility"), and its judge region label is `no_rule`, not `wrong_region`. "Other (hedged with the correct context)" is a possible second label. The cause is "wrong region", because the model gave the NI chunks to the wrong region first, and the hedge comes from that error.
- d-single-03 can also be "other (wrong unit)". The cause is "invented answer", because the answer states a fact ("12 years") that no source gives.
- The judge labels can change when the owner's hand labels (RAG 5.9) are compared with them.
