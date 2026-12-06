# Results: fix5 on the dev set

- Version: `fix5`
- Set: `dev`
- Git commit: `e45810b`
- Started: `2026-12-05T16:07:17.342595Z`
- Finished: `2026-12-05T16:08:33.107278Z`
- Forced: `false`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 15 | 5 | 4 | 3 | 3 |
| Hit@4 (page) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Hit@4 (section) | 0.917 (11/12) | 1.000 (5/5) | 0.750 (3/4) | 1.000 (3/3) | — |
| All gold sections@4 | 0.667 (2/3) | — | — | 0.667 (2/3) | — |
| Correctness (mean) | 0.667 (12) | 0.700 (5) | 0.500 (4) | 0.833 (3) | — |
| Correct / partial / wrong | 6 / 4 / 2 | 3 / 1 / 1 | 1 / 2 / 1 | 2 / 1 / 0 | — |
| Correct refusals | 1.000 (3/3) | — | — | — | 1.000 (3/3) |
| Refused / hedged / answered (unanswerable) | 3 / 0 / 0 | — | — | — | 3 / 0 / 0 |
| False refusals | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Wrong-region answers | 0.000 (0/4) | — | 0.000 (0/4) | — | — |
| Other-region sources (mean) | 0.000 (4) | — | 0.000 (4) | — | — |
| Faithfulness (mean) | 0.813 (12) | 0.768 (5) | 0.871 (4) | 0.811 (3) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Supported citations | 0.807 (71/88) | 0.781 (25/32) | 0.871 (27/31) | 0.760 (19/25) | — |
| Cost per question (mean, USD) | $0.000640 | $0.000749 | $0.000759 | $0.000745 | $0.000195 |
| Latency p50 (ms) | 6026 | 6141 | 5936 | 6044 | 1328 |
| Latency p95 (ms) | 6999 | 6728 | 7150 | 6238 | 1359 |
