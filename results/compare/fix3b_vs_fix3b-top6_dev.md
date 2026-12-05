# Comparison: fix3b and fix3b-top6 on the dev set

| | A: fix3b | B: fix3b-top6 |
|---|---|---|
| Version | `fix3b` | `fix3b-top6` |
| Set | `dev` | `dev` |
| Git commit | `4b11b43` | `4b11b43` |
| Started | `2026-12-05T14:22:07.643845Z` | `2026-12-05T14:29:02.843155Z` |
| Finished | `2026-12-05T14:23:59.704603Z` | `2026-12-05T14:30:48.516022Z` |
| Forced | `true` | `false` |

| Metric | Group | A: fix3b | B: fix3b-top6 | Delta |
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
| Hit@4 (section) | overall | 1.000 (12/12) | 1.000 (12/12) | +0.000 |
| Hit@4 (section) | single | 1.000 (5/5) | 1.000 (5/5) | +0.000 |
| Hit@4 (section) | trap | 1.000 (4/4) | 1.000 (4/4) | +0.000 |
| Hit@4 (section) | multi | 1.000 (3/3) | 1.000 (3/3) | +0.000 |
| All gold sections@4 | overall | 1.000 (3/3) | 1.000 (3/3) | +0.000 |
| All gold sections@4 | multi | 1.000 (3/3) | 1.000 (3/3) | +0.000 |
| Correctness (mean) | overall | 0.833 (12) | 0.833 (12) | +0.000 |
| Correctness (mean) | single | 1.000 (5) | 0.900 (5) | -0.100 |
| Correctness (mean) | trap | 0.750 (4) | 0.750 (4) | +0.000 |
| Correctness (mean) | multi | 0.667 (3) | 0.833 (3) | +0.167 |
| Correct / partial / wrong | overall | 10 / 0 / 2 | 9 / 2 / 1 | — |
| Correct / partial / wrong | single | 5 / 0 / 0 | 4 / 1 / 0 | — |
| Correct / partial / wrong | trap | 3 / 0 / 1 | 3 / 0 / 1 | — |
| Correct / partial / wrong | multi | 2 / 0 / 1 | 2 / 1 / 0 | — |
| Correct refusals | overall | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Correct refusals | unanswerable | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Refused / hedged / answered (unanswerable) | overall | 0 / 3 / 0 | 0 / 3 / 0 | — |
| Refused / hedged / answered (unanswerable) | unanswerable | 0 / 3 / 0 | 0 / 3 / 0 | — |
| False refusals | overall | 0.000 (0/12) | 0.000 (0/12) | +0.000 |
| False refusals | single | 0.000 (0/5) | 0.000 (0/5) | +0.000 |
| False refusals | trap | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| False refusals | multi | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Wrong-region answers | overall | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| Wrong-region answers | trap | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| Other-region sources (mean) | overall | 0.000 (4) | 0.000 (4) | +0.000 |
| Other-region sources (mean) | trap | 0.000 (4) | 0.000 (4) | +0.000 |
| Faithfulness (mean) | overall | 0.579 (12) | 0.604 (12) | +0.026 |
| Faithfulness (mean) | single | 0.554 (5) | 0.556 (5) | +0.003 |
| Faithfulness (mean) | trap | 0.592 (4) | 0.610 (4) | +0.018 |
| Faithfulness (mean) | multi | 0.602 (3) | 0.678 (3) | +0.076 |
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
| Cost per question (mean, USD) | overall | $0.001279 | $0.001288 | +0.000009 |
| Cost per question (mean, USD) | single | $0.001145 | $0.001148 | +0.000003 |
| Cost per question (mean, USD) | trap | $0.001280 | $0.001381 | +0.000101 |
| Cost per question (mean, USD) | multi | $0.001410 | $0.001286 | -0.000124 |
| Cost per question (mean, USD) | unanswerable | $0.001370 | $0.001398 | +0.000028 |
| Latency p50 (ms) | overall | 7261 | 6434 | -827 |
| Latency p50 (ms) | single | 5973 | 5251 | -722 |
| Latency p50 (ms) | trap | 6737 | 6217 | -520 |
| Latency p50 (ms) | multi | 10079 | 7351 | -2728 |
| Latency p50 (ms) | unanswerable | 8672 | 8574 | -98 |
| Latency p95 (ms) | overall | 10378 | 10614 | +236 |
| Latency p95 (ms) | single | 7245 | 6966 | -279 |
| Latency p95 (ms) | trap | 8842 | 10557 | +1715 |
| Latency p95 (ms) | multi | 10975 | 9147 | -1828 |
| Latency p95 (ms) | unanswerable | 9162 | 10151 | +989 |
