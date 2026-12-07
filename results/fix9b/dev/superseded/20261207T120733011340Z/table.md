# Results: fix9b on the dev set

- Version: `fix9b`
- Set: `dev`
- Git commit: `5811dac`
- Started: `2026-12-07T11:53:40.666816Z`
- Finished: `2026-12-07T11:55:13.039331Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 34 | 12 | 8 | 7 | 7 |
| Hit@4 (page) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.889 (27) | 0.875 (12) | 0.875 (8) | 0.929 (7) | — |
| Correct / partial / wrong | 22 / 4 / 1 | 10 / 1 / 1 | 6 / 2 / 0 | 6 / 1 / 0 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.037 (1/27) | 0.083 (1/12) | 0.000 (0/8) | 0.000 (0/7) | — |
| Wrong-region answers | 0.000 (0/8) | — | 0.000 (0/8) | — | — |
| Other-region sources (mean) | 0.000 (8) | — | 0.000 (8) | — | — |
| Faithfulness (mean) | 0.842 (27) | 0.796 (12) | 0.899 (8) | 0.856 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Supported citations | 0.867 (195/225) | 0.923 (72/78) | 0.765 (65/85) | 0.935 (58/62) | — |
| Cost per question (mean, USD) | $0.007786 | $0.007335 | $0.009805 | $0.008848 | $0.005189 |
| Latency p50 (ms) | 2805 | 2670 | 3092 | 3274 | 1384 |
| Latency p95 (ms) | 4317 | 3746 | 4593 | 4221 | 1549 |
| First words p50 (ms) | 1132 | 1026 | 1142 | 1124 | 1200 |
| First words p95 (ms) | 1427 | 1323 | 1548 | 1367 | 1411 |
