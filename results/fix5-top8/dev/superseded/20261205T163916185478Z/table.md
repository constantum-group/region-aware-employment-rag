# Results: fix5-top8 on the dev set

- Version: `fix5-top8`
- Set: `dev`
- Git commit: `e45810b`
- Started: `2026-12-05T16:13:59.341484Z`
- Finished: `2026-12-05T16:15:16.525348Z`
- Forced: `false`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 15 | 5 | 4 | 3 | 3 |
| Hit@4 (page) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Hit@4 (section) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| All gold sections@4 | 1.000 (3/3) | — | — | 1.000 (3/3) | — |
| Correctness (mean) | 0.792 (12) | 0.900 (5) | 0.750 (4) | 0.667 (3) | — |
| Correct / partial / wrong | 8 / 3 / 1 | 4 / 1 / 0 | 2 / 2 / 0 | 2 / 0 / 1 | — |
| Correct refusals | 1.000 (3/3) | — | — | — | 1.000 (3/3) |
| Refused / hedged / answered (unanswerable) | 3 / 0 / 0 | — | — | — | 3 / 0 / 0 |
| False refusals | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Wrong-region answers | 0.000 (0/4) | — | 0.000 (0/4) | — | — |
| Other-region sources (mean) | 0.000 (4) | — | 0.000 (4) | — | — |
| Faithfulness (mean) | 0.781 (12) | 0.696 (5) | 0.855 (4) | 0.824 (3) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Supported citations | 0.772 (61/79) | 0.846 (22/26) | 0.710 (22/31) | 0.773 (17/22) | — |
| Cost per question (mean, USD) | $0.000758 | $0.000765 | $0.001009 | $0.000869 | $0.000300 |
| Latency p50 (ms) | 5251 | 5044 | 6399 | 6383 | 1337 |
| Latency p95 (ms) | 8614 | 5640 | 8480 | 8317 | 2535 |
