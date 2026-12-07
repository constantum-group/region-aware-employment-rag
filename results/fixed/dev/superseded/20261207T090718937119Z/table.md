# Results: fixed on the dev set

- Version: `fixed`
- Set: `dev`
- Git commit: `086a22e`
- Started: `2026-12-07T08:50:33.457873Z`
- Finished: `2026-12-07T08:53:47.374672Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 34 | 12 | 8 | 7 | 7 |
| Hit@4 (page) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.889 (27) | 0.917 (12) | 0.875 (8) | 0.857 (7) | — |
| Correct / partial / wrong | 23 / 2 / 2 | 11 / 0 / 1 | 6 / 2 / 0 | 6 / 0 / 1 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.037 (1/27) | 0.083 (1/12) | 0.000 (0/8) | 0.000 (0/7) | — |
| Wrong-region answers | 0.000 (0/8) | — | 0.000 (0/8) | — | — |
| Other-region sources (mean) | 0.000 (8) | — | 0.000 (8) | — | — |
| Faithfulness (mean) | 0.851 (27) | 0.852 (12) | 0.859 (8) | 0.838 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Supported citations | 0.841 (191/227) | 0.882 (67/76) | 0.784 (76/97) | 0.889 (48/54) | — |
| Cost per question (mean, USD) | $0.000815 | $0.000827 | $0.001083 | $0.000997 | $0.000308 |
| Latency p50 (ms) | 6212 | 5950 | 7118 | 7122 | 1673 |
| Latency p95 (ms) | 9906 | 9199 | 10262 | 8990 | 1800 |
