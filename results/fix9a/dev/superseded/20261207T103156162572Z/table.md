# Results: fix9a on the dev set

- Version: `fix9a`
- Set: `dev`
- Git commit: `5811dac`
- Started: `2026-12-07T10:17:46.314912Z`
- Finished: `2026-12-07T10:18:55.820600Z`
- Forced: `false`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 34 | 12 | 8 | 7 | 7 |
| Hit@4 (page) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.833 (27) | 0.875 (12) | 0.750 (8) | 0.857 (7) | — |
| Correct / partial / wrong | 21 / 3 / 3 | 10 / 1 / 1 | 5 / 2 / 1 | 6 / 0 / 1 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.037 (1/27) | 0.083 (1/12) | 0.000 (0/8) | 0.000 (0/7) | — |
| Wrong-region answers | 0.125 (1/8) | — | 0.125 (1/8) | — | — |
| Other-region sources (mean) | 0.000 (8) | — | 0.000 (8) | — | — |
| Faithfulness (mean) | 0.753 (27) | 0.709 (12) | 0.781 (8) | 0.798 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Supported citations | 0.799 (155/194) | 0.870 (60/69) | 0.729 (51/70) | 0.800 (44/55) | — |
| Cost per question (mean, USD) | $0.000383 | $0.000367 | $0.000472 | $0.000430 | $0.000264 |
| Latency p50 (ms) | 2067 | 2057 | 2424 | 2478 | 1246 |
| Latency p95 (ms) | 3008 | 2664 | 3390 | 2879 | 1421 |
| First words p50 (ms) | 1294 | 1314 | 1297 | 1279 | 1221 |
| First words p95 (ms) | 1473 | 1726 | 1362 | 1318 | 1339 |
