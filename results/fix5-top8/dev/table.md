# Results: fix5-top8 on the dev set

- Version: `fix5-top8`
- Set: `dev`
- Git commit: `e45810b`
- Started: `2026-12-05T16:45:16.130131Z`
- Finished: `2026-12-05T16:46:37.954509Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 15 | 5 | 4 | 3 | 3 |
| Hit@4 (page) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Hit@4 (section) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| All gold sections@4 | 1.000 (3/3) | — | — | 1.000 (3/3) | — |
| Correctness (mean) | 0.833 (12) | 1.000 (5) | 0.750 (4) | 0.667 (3) | — |
| Correct / partial / wrong | 9 / 2 / 1 | 5 / 0 / 0 | 2 / 2 / 0 | 2 / 0 / 1 | — |
| Correct refusals | 1.000 (3/3) | — | — | — | 1.000 (3/3) |
| Refused / hedged / answered (unanswerable) | 3 / 0 / 0 | — | — | — | 3 / 0 / 0 |
| False refusals | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Wrong-region answers | 0.000 (0/4) | — | 0.000 (0/4) | — | — |
| Other-region sources (mean) | 0.000 (4) | — | 0.000 (4) | — | — |
| Faithfulness (mean) | 0.777 (12) | 0.668 (5) | 0.861 (4) | 0.845 (3) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Supported citations | 0.756 (65/86) | 0.852 (23/27) | 0.676 (23/34) | 0.760 (19/25) | — |
| Cost per question (mean, USD) | $0.000804 | $0.000818 | $0.001015 | $0.001004 | $0.000298 |
| Latency p50 (ms) | 5995 | 5366 | 6720 | 7470 | 1519 |
| Latency p95 (ms) | 8792 | 7222 | 8794 | 8561 | 1532 |
