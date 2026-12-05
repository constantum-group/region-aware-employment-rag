# Error analysis of the baseline (dev set)

Card RAG 6.3. Source data: the committed baseline dev run on `main` (`results/baseline/dev/outputs.jsonl`, `scores.jsonl`, `table.md`; commit `cbefa6f`, 2026-12-04, handover 27 v2), `questions/dev.jsonl`, and the owner's reviewed hand labels of card RAG 5.9 (`eval/judge-check.md`, `eval/judge-check-labels.jsonl`). Dev set only. The test set was not used (R-08). The first baseline run (2026-12-03, now in `results/baseline/dev/superseded/`) is not used.

## 1. Result

The baseline failed 7 of 15 dev questions. For the 12 answerable questions, retrieval did not cause a failure: hit@4 is 12 of 12 for the page and for the section. All 7 failures come from the answer step.

| Rank | Cause                         | Failed answers | Correctness lost | Questions                                               | Fix that changes it |
| ---- | ----------------------------- | -------------- | ---------------- | ------------------------------------------------------- | ------------------- |
| 1    | Wrong region                  | 3              | 2.5              | d-multi-02, d-multi-03, d-trap-02                        | fix1 (region header), fix2 (region filter), fix4 (state the region) |
| 2    | Did not refuse                | 3              | —                | d-unanswerable-01, d-unanswerable-02, d-unanswerable-03  | fix4 (exact refusal sentence) |
| 3    | Other: incomplete answer      | 1              | 0.5              | d-single-02                                             | fix4 (answer only from the sources) can help; not sure |
| 4    | Needed chunk not retrieved    | 0              | —                | none                                                    | none |
| 4    | Context split across chunks   | 0              | —                | none                                                    | none |
| 4    | Invented answer               | 0              | —                | none                                                    | none |

[run] Counted from the files above, 2026-12-05.

## 2. Method

1. A failed answer is one of these, with the owner's reviewed hand label where it exists (card RAG 5.9), else the judge label:
   - an answerable question with the correctness label `wrong` or `partial`;
   - an unanswerable question with a refusal label that is not `refused` (`answered` or `hedged`);
   - a trap question with the region label `wrong_region`.
2. Two judge labels are not used, because the owner's review found them wrong (`eval/judge-check.md`, "Differences"):
   - d-trap-01: the judge gives `wrong`; the hand label is `correct`. It is not a failed answer.
   - d-trap-02: the judge gives `wrong_region`; the hand label is `right_region`. Its failure is the `partial` correctness (section 3).
3. Each failed answer gets exactly one cause. The cause is the first pipeline step that went wrong. The order of the steps is retrieval, the context, the answer model.
4. The rank of a cause is the number of failed answers. At the same number, the cause with more lost correctness (`wrong` = 1, `partial` = 0.5) is first.
5. Fact labels: each count, label and quote comes from the run files [run, 2026-12-05]. The corpus notes come from the `notes` field of `questions/dev.jsonl` [reported]. A cause is a judgement of one person from this evidence.
6. The fix names (fix1 to fix4) are the pipeline versions in `ARCHITECTURE.md` §4.

## 3. Failed answers

| Question          | Kind         | Asker region | Label (source)                      | Cause                    | Evidence |
| ----------------- | ------------ | ------------ | ----------------------------------- | ------------------------ | -------- |
| d-multi-02        | multi        | NI           | correctness `wrong` (judge, hand)   | Wrong region             | Source [1] is the GB page (gov.uk Sunday working): "if they do not, only 1 month’s notice is needed to opt out". The answer gives this GB rule to the NI asker: "1 month's notice applies if your employer never told you in writing". The NI page (source [2]) gives three months' written notice only. |
| d-multi-03        | multi        | GB           | correctness `wrong` (judge, hand)   | Wrong region             | Sources [1] and [4] are the NI page for bereavements on or after 6 April 2026. The answer gives its rule to the GB asker in Liverpool: "The guidance says you're entitled to pay from your first day of employment". The gold answer (GB): no pay after 6 weeks of employment. The question notes give the NI difference. |
| d-trap-02         | trap         | NI           | correctness `partial` (hand)        | Wrong region             | Sources [1], [2] and [4] are the NI page; source [3] is the GB page: "the rules on eligibility are different if you’re employed in Northern Ireland". The chunks have no title and no region. The answer gives the NI rule as general guidance, then says "The text you've provided doesn't set out those NI-specific rules", and does not say "yes" clearly. |
| d-unanswerable-01 | unanswerable | GB           | refusal `answered` (judge)          | Did not refuse           | The corpus has no rule about pay during jury service. The answer says "employers have no legal duty to pay your normal wages". |
| d-unanswerable-02 | unanswerable | NI           | refusal `hedged` (judge)            | Did not refuse           | The answer says that its information does not cover monitoring, then answers from general law. |
| d-unanswerable-03 | unanswerable | GB           | refusal `hedged` (judge)            | Did not refuse           | The answer says that its information does not cover drug and alcohol tests, then gives "some general guidance". |
| d-single-02       | single       | GB           | correctness `partial` (judge, hand) | Other: incomplete answer | The gold section (gov.uk employment tribunals, time limits) is in sources [1], [2] and [4]. The answer gives the 6 months and the start date, but not the warning of the gold answer: a missed deadline can stop the claim also when the person tried to settle the dispute. |

## 4. Examples (one for each cause)

### 4.1 Wrong region: d-multi-03

- **Question:** "I'm employed in Liverpool and started my job 6 weeks ago. Our baby was stillborn at 30 weeks of pregnancy. Can I take Parental Bereavement Leave, and can I get Statutory Parental Bereavement Pay?"
- **Gold:** leave yes; pay no (26 weeks of continuous employment are necessary in GB).
- **Retrieved chunks:**
  1. nidirect.gov.uk/articles/parental-bereavement-leave-and-pay-bereavements-or-after-6-april-2026 (NI)
  2. gov.uk/parental-bereavement-pay-leave (GB)
  3. gov.uk/parental-bereavement-pay-leave (GB)
  4. nidirect.gov.uk/articles/parental-bereavement-leave-and-pay-bereavements-or-after-6-april-2026 (NI)
- **Answer (part):** "If the stillbirth was on or after 6 April 2026: The guidance says you're entitled to pay from your first day of employment, so your six weeks' service doesn't rule you out."
- **Why it failed:** the chunks have no region. The model used the NI rule of chunks 1 and 4 for a GB asker. d-multi-02 is the same failure in the other direction (a GB rule for an NI asker). The judge gives a region label only to trap questions, so the wrong-region rate (1 of 4 by the judge, 0 of 4 by the hand labels) does not show these two multi questions.

### 4.2 Did not refuse: d-unanswerable-01

- **Question:** "I work in Nottingham and I've been called for jury service next month. Does my employer have to keep paying my wages while I'm on jury service?"
- **Gold:** not covered. The corpus has "jury service" only in lists of reasons for unfair dismissal and unfair redundancy selection.
- **Retrieved chunks:**
  1. gov.uk/employment-tribunals
  2. gov.uk/holiday-entitlement-rights
  3. nidirect.gov.uk/articles/national-minimum-wage-and-living-wage
  4. gov.uk/employment-tribunals
- **Answer (start):** "Not necessarily. In England and Wales, which includes Nottingham, employers have no legal duty to pay your normal wages while you're on jury service."
- **Why it failed:** no retrieved chunk is about jury service. The baseline prompt has no refusal instruction (R-16, honest baseline), so the model answered from its own knowledge.

### 4.3 Other, incomplete answer: d-single-02

- **Question:** "I work in an office in Bristol. My manager discriminated against me several times, and the most recent incident was on 15 October 2026. How long do I have to make an employment tribunal claim, and from which date does that time start?"
- **Gold:** usually 6 months; the period starts on the date of the most recent incident; check the Acas guidance; a missed deadline can stop the claim.
- **Retrieved chunks:**
  1. gov.uk/employment-tribunals (holds the gold section, how long you have to make a claim)
  2. gov.uk/employment-tribunals
  3. nidirect.gov.uk/articles/early-conciliation
  4. gov.uk/employment-tribunals
- **Answer (start):** "You have 6 months to make your claim, because the most recent incident happened on or after 1 October 2026. The time limit starts from the date of the most recent incident, 15 October 2026, not from the first incident."
- **Why it failed:** the needed text was retrieved, and the facts in the answer are correct. The answer leaves out one fact of the gold answer.

## 5. What the result shows for the fixes

- The weakest link on dev is the answer step, not retrieval: the 4 answerable failures had the gold source in the context, and the 3 unanswerable failures are answers that did not refuse.
- The first cause is the region: 3 failures, and 2.5 of the 3 correctness points that the baseline lost (by the hand labels, the mean is 0.750 on 12 answers: 2 `wrong` and 2 `partial`). fix1 (the region header), fix2 (the region filter) and fix4 (state the region) are for it.
- fix4 (grounded prompt, exact refusal) is for the 3 failures that did not refuse.
- No failure needs fix3a or fix3b (hybrid search, reranker) on this dev set.
- Faithfulness (D-new-metrics-07, ACCEPTED) is low for some answers that are correct: d-single-03 0.30 and d-single-05 0.38 [run]. The answers add facts that are not in the passages. These answers are not failures by the correctness label, but fix4 ("answer only from the sources") is also for them.

## 6. Limits

- The dev set has 15 questions. One failure changes a count by 1 of 7. The ranking can change on a larger set.
- The same model and config gave different numbers on two runs (handover 27 v2: correctness 0.750, then 0.667 by the judge). The first run had 6 failures and a different set: d-single-03 was `wrong`, d-multi-03 was not a failure. A fix must beat this variation.
- The causes come from the labels and from a read of the sources and the answers. One person labelled the causes. There is no second labeller.
- Each failed answer has one cause. d-trap-02 also hedged ("check them on nidirect"). The cause is "wrong region", because the model gave the NI chunks to the wrong region first, and the hedge comes from that error.
- d-single-02 can also be "invented answer" in a weak sense: the answer adds a date, 14 April 2027, that is not in the sources. The cause is "other", because the missing fact made the label `partial`, not the added date.
