# Results: fix4 on the dev set

- Version: `fix4`
- Set: `dev`
- Git commit: `af7e8bc`
- Started: `2026-12-05T13:43:34.214459Z`
- Finished: `2026-12-05T13:45:04.042828Z`
- Forced: `false`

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
| Faithfulness (mean) | 0.670 (12) | 0.636 (5) | 0.648 (4) | 0.756 (3) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Supported citations | 0.571 (28/49) | 0.667 (12/18) | 0.529 (9/17) | 0.500 (7/14) | — |
| Cost per question (mean, USD) | $0.001167 | $0.001138 | $0.001279 | $0.001214 | $0.001017 |
| Latency p50 (ms) | 6254 | 6316 | 6040 | 6635 | 4911 |
| Latency p95 (ms) | 8037 | 7617 | 7361 | 8413 | 5451 |
