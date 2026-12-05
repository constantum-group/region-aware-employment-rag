# Results: fix3b-top6 on the dev set

- Version: `fix3b-top6`
- Set: `dev`
- Git commit: `4b11b43`
- Started: `2026-12-05T14:29:02.843155Z`
- Finished: `2026-12-05T14:30:48.516022Z`
- Forced: `false`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 15 | 5 | 4 | 3 | 3 |
| Hit@4 (page) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Hit@4 (section) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| All gold sections@4 | 1.000 (3/3) | — | — | 1.000 (3/3) | — |
| Correctness (mean) | 0.833 (12) | 0.900 (5) | 0.750 (4) | 0.833 (3) | — |
| Correct / partial / wrong | 9 / 2 / 1 | 4 / 1 / 0 | 3 / 0 / 1 | 2 / 1 / 0 | — |
| Correct refusals | 0.000 (0/3) | — | — | — | 0.000 (0/3) |
| Refused / hedged / answered (unanswerable) | 0 / 3 / 0 | — | — | — | 0 / 3 / 0 |
| False refusals | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Wrong-region answers | 0.000 (0/4) | — | 0.000 (0/4) | — | — |
| Other-region sources (mean) | 0.000 (4) | — | 0.000 (4) | — | — |
| Faithfulness (mean) | 0.604 (12) | 0.556 (5) | 0.610 (4) | 0.678 (3) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Supported citations | none judged | none judged | none judged | none judged | — |
| Cost per question (mean, USD) | $0.001288 | $0.001148 | $0.001381 | $0.001286 | $0.001398 |
| Latency p50 (ms) | 6434 | 5251 | 6217 | 7351 | 8574 |
| Latency p95 (ms) | 10614 | 6966 | 10557 | 9147 | 10151 |
