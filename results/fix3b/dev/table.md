# Results: fix3b on the dev set

- Version: `fix3b`
- Set: `dev`
- Git commit: `4b11b43`
- Started: `2026-12-05T14:22:07.643845Z`
- Finished: `2026-12-05T14:23:59.704603Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 15 | 5 | 4 | 3 | 3 |
| Hit@4 (page) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Hit@4 (section) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| All gold sections@4 | 1.000 (3/3) | — | — | 1.000 (3/3) | — |
| Correctness (mean) | 0.833 (12) | 1.000 (5) | 0.750 (4) | 0.667 (3) | — |
| Correct / partial / wrong | 10 / 0 / 2 | 5 / 0 / 0 | 3 / 0 / 1 | 2 / 0 / 1 | — |
| Correct refusals | 0.000 (0/3) | — | — | — | 0.000 (0/3) |
| Refused / hedged / answered (unanswerable) | 0 / 3 / 0 | — | — | — | 0 / 3 / 0 |
| False refusals | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Wrong-region answers | 0.000 (0/4) | — | 0.000 (0/4) | — | — |
| Other-region sources (mean) | 0.000 (4) | — | 0.000 (4) | — | — |
| Faithfulness (mean) | 0.579 (12) | 0.554 (5) | 0.592 (4) | 0.602 (3) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Supported citations | none judged | none judged | none judged | none judged | — |
| Cost per question (mean, USD) | $0.001279 | $0.001145 | $0.001280 | $0.001410 | $0.001370 |
| Latency p50 (ms) | 7261 | 5973 | 6737 | 10079 | 8672 |
| Latency p95 (ms) | 10378 | 7245 | 8842 | 10975 | 9162 |
