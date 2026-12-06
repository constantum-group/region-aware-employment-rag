# Comparison: fix4 and fix5-top8 on the dev set

| | A: fix4 | B: fix5-top8 |
|---|---|---|
| Version | `fix4` | `fix5-top8` |
| Set | `dev` | `dev` |
| Git commit | `af7e8bc` | `e45810b` |
| Started | `2026-12-05T13:43:34.214459Z` | `2026-12-05T16:45:16.130131Z` |
| Finished | `2026-12-05T13:45:04.042828Z` | `2026-12-05T16:46:37.954509Z` |
| Forced | `false` | `true` |

| Metric | Group | A: fix4 | B: fix5-top8 | Delta |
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
| Correctness (mean) | single | 0.900 (5) | 1.000 (5) | +0.100 |
| Correctness (mean) | trap | 0.750 (4) | 0.750 (4) | +0.000 |
| Correctness (mean) | multi | 0.833 (3) | 0.667 (3) | -0.167 |
| Correct / partial / wrong | overall | 8 / 4 / 0 | 9 / 2 / 1 | — |
| Correct / partial / wrong | single | 4 / 1 / 0 | 5 / 0 / 0 | — |
| Correct / partial / wrong | trap | 2 / 2 / 0 | 2 / 2 / 0 | — |
| Correct / partial / wrong | multi | 2 / 1 / 0 | 2 / 0 / 1 | — |
| Correct refusals | overall | 1.000 (3/3) | 1.000 (3/3) | +0.000 |
| Correct refusals | unanswerable | 1.000 (3/3) | 1.000 (3/3) | +0.000 |
| Refused / hedged / answered (unanswerable) | overall | 3 / 0 / 0 | 3 / 0 / 0 | — |
| Refused / hedged / answered (unanswerable) | unanswerable | 3 / 0 / 0 | 3 / 0 / 0 | — |
| False refusals | overall | 0.000 (0/12) | 0.000 (0/12) | +0.000 |
| False refusals | single | 0.000 (0/5) | 0.000 (0/5) | +0.000 |
| False refusals | trap | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| False refusals | multi | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Wrong-region answers | overall | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| Wrong-region answers | trap | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| Other-region sources (mean) | overall | 0.000 (4) | 0.000 (4) | +0.000 |
| Other-region sources (mean) | trap | 0.000 (4) | 0.000 (4) | +0.000 |
| Faithfulness (mean) | overall | 0.670 (12) | 0.777 (12) | +0.107 |
| Faithfulness (mean) | single | 0.636 (5) | 0.668 (5) | +0.032 |
| Faithfulness (mean) | trap | 0.648 (4) | 0.861 (4) | +0.213 |
| Faithfulness (mean) | multi | 0.756 (3) | 0.845 (3) | +0.090 |
| No faithfulness value | overall | 0 | 0 | — |
| No faithfulness value | single | 0 | 0 | — |
| No faithfulness value | trap | 0 | 0 | — |
| No faithfulness value | multi | 0 | 0 | — |
| Answers with a citation | overall | 1.000 (12/12) | 1.000 (12/12) | +0.000 |
| Answers with a citation | single | 1.000 (5/5) | 1.000 (5/5) | +0.000 |
| Answers with a citation | trap | 1.000 (4/4) | 1.000 (4/4) | +0.000 |
| Answers with a citation | multi | 1.000 (3/3) | 1.000 (3/3) | +0.000 |
| Supported citations | overall | 0.571 (28/49) | 0.756 (65/86) | +0.184 |
| Supported citations | single | 0.667 (12/18) | 0.852 (23/27) | +0.185 |
| Supported citations | trap | 0.529 (9/17) | 0.676 (23/34) | +0.147 |
| Supported citations | multi | 0.500 (7/14) | 0.760 (19/25) | +0.260 |
| Cost per question (mean, USD) | overall | $0.001167 | $0.000804 | -0.000363 |
| Cost per question (mean, USD) | single | $0.001138 | $0.000818 | -0.000320 |
| Cost per question (mean, USD) | trap | $0.001279 | $0.001015 | -0.000263 |
| Cost per question (mean, USD) | multi | $0.001214 | $0.001004 | -0.000210 |
| Cost per question (mean, USD) | unanswerable | $0.001017 | $0.000298 | -0.000720 |
| Latency p50 (ms) | overall | 6254 | 5995 | -259 |
| Latency p50 (ms) | single | 6316 | 5366 | -950 |
| Latency p50 (ms) | trap | 6040 | 6720 | +680 |
| Latency p50 (ms) | multi | 6635 | 7470 | +835 |
| Latency p50 (ms) | unanswerable | 4911 | 1519 | -3392 |
| Latency p95 (ms) | overall | 8037 | 8792 | +755 |
| Latency p95 (ms) | single | 7617 | 7222 | -395 |
| Latency p95 (ms) | trap | 7361 | 8794 | +1433 |
| Latency p95 (ms) | multi | 8413 | 8561 | +148 |
| Latency p95 (ms) | unanswerable | 5451 | 1532 | -3919 |
