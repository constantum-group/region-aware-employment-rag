# Comparison: fix4 and fix5 on the dev set

| | A: fix4 | B: fix5 |
|---|---|---|
| Version | `fix4` | `fix5` |
| Set | `dev` | `dev` |
| Git commit | `af7e8bc` | `e45810b` |
| Started | `2026-12-05T13:43:34.214459Z` | `2026-12-05T16:28:31.601149Z` |
| Finished | `2026-12-05T13:45:04.042828Z` | `2026-12-05T16:34:14.643581Z` |
| Forced | `false` | `true` |

| Metric | Group | A: fix4 | B: fix5 | Delta |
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
| Hit@4 (section) | overall | 1.000 (12/12) | 0.917 (11/12) | -0.083 |
| Hit@4 (section) | single | 1.000 (5/5) | 1.000 (5/5) | +0.000 |
| Hit@4 (section) | trap | 1.000 (4/4) | 0.750 (3/4) | -0.250 |
| Hit@4 (section) | multi | 1.000 (3/3) | 1.000 (3/3) | +0.000 |
| All gold sections@4 | overall | 1.000 (3/3) | 0.667 (2/3) | -0.333 |
| All gold sections@4 | multi | 1.000 (3/3) | 0.667 (2/3) | -0.333 |
| Correctness (mean) | overall | 0.833 (12) | 0.750 (12) | -0.083 |
| Correctness (mean) | single | 0.900 (5) | 1.000 (5) | +0.100 |
| Correctness (mean) | trap | 0.750 (4) | 0.500 (4) | -0.250 |
| Correctness (mean) | multi | 0.833 (3) | 0.667 (3) | -0.167 |
| Correct / partial / wrong | overall | 8 / 4 / 0 | 9 / 0 / 3 | — |
| Correct / partial / wrong | single | 4 / 1 / 0 | 5 / 0 / 0 | — |
| Correct / partial / wrong | trap | 2 / 2 / 0 | 2 / 0 / 2 | — |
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
| Faithfulness (mean) | overall | 0.670 (12) | 0.847 (12) | +0.177 |
| Faithfulness (mean) | single | 0.636 (5) | 0.813 (5) | +0.177 |
| Faithfulness (mean) | trap | 0.648 (4) | 0.915 (4) | +0.267 |
| Faithfulness (mean) | multi | 0.756 (3) | 0.815 (3) | +0.059 |
| No faithfulness value | overall | 0 | 0 | — |
| No faithfulness value | single | 0 | 0 | — |
| No faithfulness value | trap | 0 | 0 | — |
| No faithfulness value | multi | 0 | 0 | — |
| Answers with a citation | overall | 1.000 (12/12) | 1.000 (12/12) | +0.000 |
| Answers with a citation | single | 1.000 (5/5) | 1.000 (5/5) | +0.000 |
| Answers with a citation | trap | 1.000 (4/4) | 1.000 (4/4) | +0.000 |
| Answers with a citation | multi | 1.000 (3/3) | 1.000 (3/3) | +0.000 |
| Supported citations | overall | 0.571 (28/49) | 0.734 (69/94) | +0.163 |
| Supported citations | single | 0.667 (12/18) | 0.839 (26/31) | +0.172 |
| Supported citations | trap | 0.529 (9/17) | 0.655 (19/29) | +0.126 |
| Supported citations | multi | 0.500 (7/14) | 0.706 (24/34) | +0.206 |
| Cost per question (mean, USD) | overall | $0.001167 | $0.000696 | -0.000471 |
| Cost per question (mean, USD) | single | $0.001138 | $0.000736 | -0.000402 |
| Cost per question (mean, USD) | trap | $0.001279 | $0.000880 | -0.000399 |
| Cost per question (mean, USD) | multi | $0.001214 | $0.000885 | -0.000329 |
| Cost per question (mean, USD) | unanswerable | $0.001017 | $0.000193 | -0.000824 |
| Latency p50 (ms) | overall | 6254 | 5763 | -491 |
| Latency p50 (ms) | single | 6316 | 5389 | -927 |
| Latency p50 (ms) | trap | 6040 | 6304 | +264 |
| Latency p50 (ms) | multi | 6635 | 6842 | +207 |
| Latency p50 (ms) | unanswerable | 4911 | 1279 | -3632 |
| Latency p95 (ms) | overall | 8037 | 7968 | -69 |
| Latency p95 (ms) | single | 7617 | 7095 | -522 |
| Latency p95 (ms) | trap | 7361 | 8403 | +1042 |
| Latency p95 (ms) | multi | 8413 | 7551 | -862 |
| Latency p95 (ms) | unanswerable | 5451 | 1306 | -4145 |
