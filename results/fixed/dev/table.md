# Results: fixed on the dev set

- Version: `fixed`
- Set: `dev`
- Git commit: `086a22e`
- Started: `2026-12-07T09:07:18.937088Z`
- Finished: `2026-12-07T09:10:34.677452Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 34 | 12 | 8 | 7 | 7 |
| Hit@4 (page) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.907 (27) | 0.917 (12) | 0.875 (8) | 0.929 (7) | — |
| Correct / partial / wrong | 23 / 3 / 1 | 11 / 0 / 1 | 6 / 2 / 0 | 6 / 1 / 0 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.037 (1/27) | 0.083 (1/12) | 0.000 (0/8) | 0.000 (0/7) | — |
| Wrong-region answers | 0.000 (0/8) | — | 0.000 (0/8) | — | — |
| Other-region sources (mean) | 0.000 (8) | — | 0.000 (8) | — | — |
| Faithfulness (mean) | 0.869 (27) | 0.816 (12) | 0.918 (8) | 0.904 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Supported citations | 0.829 (179/216) | 0.895 (68/76) | 0.738 (62/84) | 0.875 (49/56) | — |
| Cost per question (mean, USD) | $0.000817 | $0.000792 | $0.001123 | $0.001018 | $0.000308 |
| Latency p50 (ms) | 6424 | 6320 | 7838 | 7047 | 1656 |
| Latency p95 (ms) | 9204 | 6919 | 9440 | 10614 | 1754 |
