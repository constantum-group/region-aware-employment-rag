# Comparison: fix3a and fix3b on the dev set

| | A: fix3a | B: fix3b |
|---|---|---|
| Version | `fix3a` | `fix3b` |
| Set | `dev` | `dev` |
| Git commit | `4b11b43` | `4b11b43` |
| Started | `2026-12-05T14:13:00.516258Z` | `2026-12-05T14:22:07.643845Z` |
| Finished | `2026-12-05T14:14:07.274282Z` | `2026-12-05T14:23:59.704603Z` |
| Forced | `false` | `true` |

| Metric | Group | A: fix3a | B: fix3b | Delta |
|---|---|---:|---:|---:|
| Questions | overall | 15 | 15 | — |
| Questions | single | 5 | 5 | — |
| Questions | trap | 4 | 4 | — |
| Questions | multi | 3 | 3 | — |
| Questions | unanswerable | 3 | 3 | — |
| Hit@4 (page) | overall | 1.000 (12/12) | 1.000 (12/12) | +0.000 |
| Hit@4 (page) | single | 1.000 (5/5) | 1.000 (5/5) | +0.000 |
| Hit@4 (page) | trap | 1.000 (4/4) | 1.000 (4/4) | +0.000 |
| Hit@4 (page) | multi | 1.000 (3/3) | 1.000 (3/3) | +0.000 |
| Hit@4 (section) | overall | 0.917 (11/12) | 1.000 (12/12) | +0.083 |
| Hit@4 (section) | single | 1.000 (5/5) | 1.000 (5/5) | +0.000 |
| Hit@4 (section) | trap | 0.750 (3/4) | 1.000 (4/4) | +0.250 |
| Hit@4 (section) | multi | 1.000 (3/3) | 1.000 (3/3) | +0.000 |
| All gold sections@4 | overall | 0.667 (2/3) | 1.000 (3/3) | +0.333 |
| All gold sections@4 | multi | 0.667 (2/3) | 1.000 (3/3) | +0.333 |
| Correctness (mean) | overall | 0.750 (12) | 0.833 (12) | +0.083 |
| Correctness (mean) | single | 1.000 (5) | 1.000 (5) | +0.000 |
| Correctness (mean) | trap | 0.500 (4) | 0.750 (4) | +0.250 |
| Correctness (mean) | multi | 0.667 (3) | 0.667 (3) | +0.000 |
| Correct / partial / wrong | overall | 7 / 4 / 1 | 10 / 0 / 2 | — |
| Correct / partial / wrong | single | 5 / 0 / 0 | 5 / 0 / 0 | — |
| Correct / partial / wrong | trap | 1 / 2 / 1 | 3 / 0 / 1 | — |
| Correct / partial / wrong | multi | 1 / 2 / 0 | 2 / 0 / 1 | — |
| Correct refusals | overall | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Correct refusals | unanswerable | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Refused / hedged / answered (unanswerable) | overall | 0 / 2 / 1 | 0 / 3 / 0 | — |
| Refused / hedged / answered (unanswerable) | unanswerable | 0 / 2 / 1 | 0 / 3 / 0 | — |
| False refusals | overall | 0.000 (0/12) | 0.000 (0/12) | +0.000 |
| False refusals | single | 0.000 (0/5) | 0.000 (0/5) | +0.000 |
| False refusals | trap | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| False refusals | multi | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Wrong-region answers | overall | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| Wrong-region answers | trap | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| Other-region sources (mean) | overall | 0.000 (4) | 0.000 (4) | +0.000 |
| Other-region sources (mean) | trap | 0.000 (4) | 0.000 (4) | +0.000 |
| Faithfulness (mean) | overall | 0.568 (12) | 0.579 (12) | +0.011 |
| Faithfulness (mean) | single | 0.628 (5) | 0.554 (5) | -0.075 |
| Faithfulness (mean) | trap | 0.426 (4) | 0.592 (4) | +0.165 |
| Faithfulness (mean) | multi | 0.656 (3) | 0.602 (3) | -0.054 |
| No faithfulness value | overall | 0 | 0 | — |
| No faithfulness value | single | 0 | 0 | — |
| No faithfulness value | trap | 0 | 0 | — |
| No faithfulness value | multi | 0 | 0 | — |
| Answers with a citation | overall | 0.000 (0/12) | 0.000 (0/12) | +0.000 |
| Answers with a citation | single | 0.000 (0/5) | 0.000 (0/5) | +0.000 |
| Answers with a citation | trap | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| Answers with a citation | multi | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Supported citations | overall | none judged | none judged | — |
| Supported citations | single | none judged | none judged | — |
| Supported citations | trap | none judged | none judged | — |
| Supported citations | multi | none judged | none judged | — |
| Cost per question (mean, USD) | overall | $0.000486 | $0.001279 | +0.000793 |
| Cost per question (mean, USD) | single | $0.000390 | $0.001145 | +0.000755 |
| Cost per question (mean, USD) | trap | $0.000456 | $0.001280 | +0.000824 |
| Cost per question (mean, USD) | multi | $0.000566 | $0.001410 | +0.000844 |
| Cost per question (mean, USD) | unanswerable | $0.000607 | $0.001370 | +0.000763 |
| Latency p50 (ms) | overall | 3580 | 7261 | +3681 |
| Latency p50 (ms) | single | 3310 | 5973 | +2663 |
| Latency p50 (ms) | trap | 3524 | 6737 | +3213 |
| Latency p50 (ms) | multi | 4387 | 10079 | +5692 |
| Latency p50 (ms) | unanswerable | 6070 | 8672 | +2602 |
| Latency p95 (ms) | overall | 7653 | 10378 | +2725 |
| Latency p95 (ms) | single | 4178 | 7245 | +3067 |
| Latency p95 (ms) | trap | 4464 | 8842 | +4378 |
| Latency p95 (ms) | multi | 7884 | 10975 | +3091 |
| Latency p95 (ms) | unanswerable | 7256 | 9162 | +1906 |
