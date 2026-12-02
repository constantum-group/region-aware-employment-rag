# Spot-check of the test set (card RAG 3.7)

The sample: `make spot-check` (`spot_check_size` 10, `spot_check_seed` 20261202, `config/questions.yaml`), output in `logs/commands/88-spot-check-sample.txt`, 2026-12-02. It was drawn from `questions/test.jsonl` of `main` `b794adb` (sha256 `ead82ec05d0556a3146abae5da17af70e4fa2e81f59b9d83c19deb9dae63e3e3`). After the fix of row 8, `questions/test.jsonl` has sha256 `3edc433eca8588adcfc24a9dcb5c07bf7bf81d3bf1ef89f9e72b2b77897606f1`: this is the file that the freeze (card RAG 3.8) records. The fix changes only a `notes` text, so the ids and the sample do not change.

The check: each gold answer and each gold source against the raw page of `corpus-v1` in `data/raw/` (the snapshot of 2026-11-29), not against `data/processed/`. For an unanswerable question: a search of all 45 raw files (the page text and the page markup). The agent did the check on 2026-12-02. The owner confirms or changes each line in the diff of the pull request of card RAG 3.7 (D-new-questions-10).

Result: 9 ok, 1 fixed (row 8: a `notes` text, not a gold answer). The code review found the error of row 8.

| # | ID | Kind | Result | Note |
|---|---|---|---|---|
| 1 | t-single-03 | single | ok | GB raw `maternity-pay-leave` (part "leave"): "Statutory Maternity Leave is 52 weeks", "Ordinary Maternity Leave - first 26 weeks", "Additional Maternity Leave - last 26 weeks". |
| 2 | t-single-12 | single | ok | NI raw `working-time-limits-48-hour-week`: "Young workers cannot usually be made to work more than eight hours a day or 40 hours a week. These hours can't be averaged over a longer period. There are some exceptions to these rules." |
| 3 | t-multi-01 | multi | ok | GB raw `maternity-pay-leave`: part "eligibility" gives £129 a week, 26 weeks of continuous work into the qualifying week (the 15th week before the expected week of childbirth), and the notice and proof; part "pay" gives up to 39 weeks, 90% for the first 6 weeks, then £194.32 or 90% (the lower) for 33 weeks, tax and National Insurance deducted. The arithmetic (90% of £500 = £450) is correct. |
| 4 | t-single-01 | single | ok | GB raw `holiday-entitlement-rights`: "Statutory paid holiday entitlement is limited to 28 days. For example, staff working 6 days a week are only entitled to 28 days' paid holiday." |
| 5 | t-trap-10 | trap | ok | NI raw `what-do-if-you-are-unfairly-dismissed`: "normally need one year's service first"; "within three months of being dismissed". Notes (GB rule): GB raw `dismissal` gives "normally 2 years"; GB raw `employment-tribunals` gives 6 months on or after 1 October 2026 and 3 months before that date. |
| 6 | t-single-08 | single | ok | GB raw `paternity-pay-leave` (part "leave"): unpaid leave to go to 2 antenatal appointments; "up to 6 and a half hours per appointment. Your employer can choose to give you longer." |
| 7 | t-unanswerable-02 | unanswerable | ok | No raw file has "tattoo" or "dress code". |
| 8 | t-unanswerable-05 | unanswerable | fixed | "probation" is only in NI raw `sick-pay-rights` (a company sick pay scheme after a three-month probationary period). No raw file gives a limit on probation. Fix: the `notes` said that "trial period" is only on a GB redundancy page; NI raw `redundancy-pay` also has it (the same meaning: a new job offered in a redundancy). The gold answer "not covered" does not change. |
| 9 | t-unanswerable-06 | unanswerable | ok | No raw file has "job reference", "give you a reference" or "reference for". "reference" is only in "reference period" and "pay reference period". |
| 10 | t-unanswerable-01 | unanswerable | ok | No raw file has "Dublin". "Republic of Ireland" is only in a site navigation link of NI raw `bank-holidays` ("Find a job in Republic of Ireland"), which is not page content and is not in `corpus-v1`. No raw file gives a holiday rule of the Republic of Ireland. |
