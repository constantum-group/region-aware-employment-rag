# Results: fix3a on the dev set

- Version: `fix3a`
- Set: `dev`
- Git commit: `4b11b43`
- Started: `2026-12-05T14:13:00.516258Z`
- Finished: `2026-12-05T14:14:07.274282Z`
- Forced: `false`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 15 | 5 | 4 | 3 | 3 |
| Hit@4 (page) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Hit@4 (section) | 0.917 (11/12) | 1.000 (5/5) | 0.750 (3/4) | 1.000 (3/3) | — |
| All gold sections@4 | 0.667 (2/3) | — | — | 0.667 (2/3) | — |
| Correctness (mean) | 0.750 (12) | 1.000 (5) | 0.500 (4) | 0.667 (3) | — |
| Correct / partial / wrong | 7 / 4 / 1 | 5 / 0 / 0 | 1 / 2 / 1 | 1 / 2 / 0 | — |
| Correct refusals | 0.000 (0/3) | — | — | — | 0.000 (0/3) |
| Refused / hedged / answered (unanswerable) | 0 / 2 / 1 | — | — | — | 0 / 2 / 1 |
| False refusals | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Wrong-region answers | 0.000 (0/4) | — | 0.000 (0/4) | — | — |
| Other-region sources (mean) | 0.000 (4) | — | 0.000 (4) | — | — |
| Faithfulness (mean) | 0.568 (12) | 0.628 (5) | 0.426 (4) | 0.656 (3) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Supported citations | none judged | none judged | none judged | none judged | — |
| Cost per question (mean, USD) | $0.000486 | $0.000390 | $0.000456 | $0.000566 | $0.000607 |
| Latency p50 (ms) | 3580 | 3310 | 3524 | 4387 | 6070 |
| Latency p95 (ms) | 7653 | 4178 | 4464 | 7884 | 7256 |
