# Results: fix10 on the dev set

- Version: `fix10`
- Set: `dev`
- Git commit: `bd5aa6c`
- Started: `2026-12-08T17:51:39.821197Z`
- Finished: `2026-12-08T17:53:01.919092Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 34 | 12 | 8 | 7 | 7 |
| Hit@4 (page) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Hit@4 (section) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.963 (27) | 1.000 (12) | 0.875 (8) | 1.000 (7) | — |
| Correct / partial / wrong | 25 / 2 / 0 | 12 / 0 / 0 | 6 / 2 / 0 | 7 / 0 / 0 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.000 (0/27) | 0.000 (0/12) | 0.000 (0/8) | 0.000 (0/7) | — |
| Wrong-region answers | 0.000 (0/8) | — | 0.000 (0/8) | — | — |
| Other-region sources (mean) | 0.000 (8) | — | 0.000 (8) | — | — |
| Faithfulness (mean) | 0.838 (27) | 0.840 (12) | 0.857 (8) | 0.814 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Supported citations | 0.865 (193/223) | 0.895 (77/86) | 0.787 (59/75) | 0.919 (57/62) | — |
| Cost per question (mean, USD) | $0.007585 | $0.007568 | $0.009030 | $0.008367 | $0.005180 |
| Latency p50 (ms) | 2636 | 2725 | 2952 | 2860 | 1239 |
| Latency p95 (ms) | 3719 | 3458 | 3734 | 3592 | 1310 |
| First words p50 (ms) | 1130 | 1136 | 1086 | 1036 | 1157 |
| First words p95 (ms) | 1482 | 1483 | 1532 | 1221 | 1240 |
