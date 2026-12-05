# Results: fix2 on the dev set

- Version: `fix2`
- Set: `dev`
- Git commit: `4b11b43`
- Started: `2026-12-05T14:06:51.176063Z`
- Finished: `2026-12-05T14:08:04.345904Z`
- Forced: `false`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 15 | 5 | 4 | 3 | 3 |
| Hit@4 (page) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Hit@4 (section) | 0.917 (11/12) | 1.000 (5/5) | 0.750 (3/4) | 1.000 (3/3) | — |
| All gold sections@4 | 0.667 (2/3) | — | — | 0.667 (2/3) | — |
| Correctness (mean) | 0.667 (12) | 0.800 (5) | 0.625 (4) | 0.500 (3) | — |
| Correct / partial / wrong | 7 / 2 / 3 | 4 / 0 / 1 | 2 / 1 / 1 | 1 / 1 / 1 | — |
| Correct refusals | 0.000 (0/3) | — | — | — | 0.000 (0/3) |
| Refused / hedged / answered (unanswerable) | 0 / 2 / 1 | — | — | — | 0 / 2 / 1 |
| False refusals | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Wrong-region answers | 0.000 (0/4) | — | 0.000 (0/4) | — | — |
| Other-region sources (mean) | 0.000 (4) | — | 0.000 (4) | — | — |
| Faithfulness (mean) | 0.554 (12) | 0.568 (5) | 0.485 (4) | 0.622 (3) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Supported citations | none judged | none judged | none judged | none judged | — |
| Cost per question (mean, USD) | $0.000521 | $0.000403 | $0.000530 | $0.000716 | $0.000512 |
| Latency p50 (ms) | 4740 | 3634 | 4725 | 8315 | 5366 |
| Latency p95 (ms) | 8374 | 4720 | 5089 | 8492 | 5563 |
