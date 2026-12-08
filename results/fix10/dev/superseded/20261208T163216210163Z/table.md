# Results: fix10 on the dev set

- Version: `fix10`
- Set: `dev`
- Git commit: `bd5aa6c`
- Started: `2026-12-08T16:00:14.194137Z`
- Finished: `2026-12-08T16:01:39.763387Z`
- Forced: `false`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 34 | 12 | 8 | 7 | 7 |
| Hit@4 (page) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Hit@4 (section) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.944 (27) | 1.000 (12) | 0.812 (8) | 1.000 (7) | — |
| Correct / partial / wrong | 25 / 1 / 1 | 12 / 0 / 0 | 6 / 1 / 1 | 7 / 0 / 0 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.000 (0/27) | 0.000 (0/12) | 0.000 (0/8) | 0.000 (0/7) | — |
| Wrong-region answers | 0.000 (0/8) | — | 0.000 (0/8) | — | — |
| Other-region sources (mean) | 0.000 (8) | — | 0.000 (8) | — | — |
| Faithfulness (mean) | 0.851 (27) | 0.826 (12) | 0.865 (8) | 0.879 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Supported citations | 0.869 (199/229) | 0.889 (72/81) | 0.802 (65/81) | 0.925 (62/67) | — |
| Cost per question (mean, USD) | $0.007649 | $0.007337 | $0.009411 | $0.008639 | $0.005180 |
| Latency p50 (ms) | 2606 | 2490 | 3396 | 2970 | 1246 |
| Latency p95 (ms) | 4139 | 3044 | 4162 | 4359 | 1277 |
| First words p50 (ms) | 1160 | 1138 | 1169 | 1160 | 1185 |
| First words p95 (ms) | 1549 | 1276 | 1602 | 1449 | 1242 |
