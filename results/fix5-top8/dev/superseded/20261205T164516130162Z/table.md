# Results: fix5-top8 on the dev set

- Version: `fix5-top8`
- Set: `dev`
- Git commit: `e45810b`
- Started: `2026-12-05T16:39:16.185447Z`
- Finished: `2026-12-05T16:40:34.005829Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 15 | 5 | 4 | 3 | 3 |
| Hit@4 (page) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Hit@4 (section) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| All gold sections@4 | 1.000 (3/3) | — | — | 1.000 (3/3) | — |
| Correctness (mean) | 0.833 (12) | 0.900 (5) | 0.750 (4) | 0.833 (3) | — |
| Correct / partial / wrong | 8 / 4 / 0 | 4 / 1 / 0 | 2 / 2 / 0 | 2 / 1 / 0 | — |
| Correct refusals | 1.000 (3/3) | — | — | — | 1.000 (3/3) |
| Refused / hedged / answered (unanswerable) | 3 / 0 / 0 | — | — | — | 3 / 0 / 0 |
| False refusals | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Wrong-region answers | 0.000 (0/4) | — | 0.000 (0/4) | — | — |
| Other-region sources (mean) | 0.000 (4) | — | 0.000 (4) | — | — |
| Faithfulness (mean) | 0.801 (12) | 0.725 (5) | 0.925 (4) | 0.764 (3) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Supported citations | 0.802 (69/86) | 0.792 (19/24) | 0.811 (30/37) | 0.800 (20/25) | — |
| Cost per question (mean, USD) | $0.000772 | $0.000702 | $0.001058 | $0.000980 | $0.000301 |
| Latency p50 (ms) | 5267 | 4517 | 7245 | 6498 | 1318 |
| Latency p95 (ms) | 9065 | 5132 | 8975 | 8802 | 1328 |
