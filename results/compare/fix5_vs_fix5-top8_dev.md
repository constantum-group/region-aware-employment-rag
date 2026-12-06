# Comparison: fix5 and fix5-top8 on the dev set

| | A: fix5 | B: fix5-top8 |
|---|---|---|
| Version | `fix5` | `fix5-top8` |
| Set | `dev` | `dev` |
| Git commit | `e45810b` | `e45810b` |
| Started | `2026-12-05T16:28:31.601149Z` | `2026-12-05T16:45:16.130131Z` |
| Finished | `2026-12-05T16:34:14.643581Z` | `2026-12-05T16:46:37.954509Z` |
| Forced | `true` | `true` |

| Metric | Group | A: fix5 | B: fix5-top8 | Delta |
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
| Correct / partial / wrong | overall | 9 / 0 / 3 | 9 / 2 / 1 | — |
| Correct / partial / wrong | single | 5 / 0 / 0 | 5 / 0 / 0 | — |
| Correct / partial / wrong | trap | 2 / 0 / 2 | 2 / 2 / 0 | — |
| Correct / partial / wrong | multi | 2 / 0 / 1 | 2 / 0 / 1 | — |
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
| Faithfulness (mean) | overall | 0.847 (12) | 0.777 (12) | -0.071 |
| Faithfulness (mean) | single | 0.813 (5) | 0.668 (5) | -0.145 |
| Faithfulness (mean) | trap | 0.915 (4) | 0.861 (4) | -0.054 |
| Faithfulness (mean) | multi | 0.815 (3) | 0.845 (3) | +0.031 |
| No faithfulness value | overall | 0 | 0 | — |
| No faithfulness value | single | 0 | 0 | — |
| No faithfulness value | trap | 0 | 0 | — |
| No faithfulness value | multi | 0 | 0 | — |
| Answers with a citation | overall | 1.000 (12/12) | 1.000 (12/12) | +0.000 |
| Answers with a citation | single | 1.000 (5/5) | 1.000 (5/5) | +0.000 |
| Answers with a citation | trap | 1.000 (4/4) | 1.000 (4/4) | +0.000 |
| Answers with a citation | multi | 1.000 (3/3) | 1.000 (3/3) | +0.000 |
| Supported citations | overall | 0.734 (69/94) | 0.756 (65/86) | +0.022 |
| Supported citations | single | 0.839 (26/31) | 0.852 (23/27) | +0.013 |
| Supported citations | trap | 0.655 (19/29) | 0.676 (23/34) | +0.021 |
| Supported citations | multi | 0.706 (24/34) | 0.760 (19/25) | +0.054 |
| Cost per question (mean, USD) | overall | $0.000696 | $0.000804 | +0.000108 |
| Cost per question (mean, USD) | single | $0.000736 | $0.000818 | +0.000082 |
| Cost per question (mean, USD) | trap | $0.000880 | $0.001015 | +0.000136 |
| Cost per question (mean, USD) | multi | $0.000885 | $0.001004 | +0.000118 |
| Cost per question (mean, USD) | unanswerable | $0.000193 | $0.000298 | +0.000104 |
| Latency p50 (ms) | overall | 5763 | 5995 | +232 |
| Latency p50 (ms) | single | 5389 | 5366 | -23 |
| Latency p50 (ms) | trap | 6304 | 6720 | +416 |
| Latency p50 (ms) | multi | 6842 | 7470 | +628 |
| Latency p50 (ms) | unanswerable | 1279 | 1519 | +240 |
| Latency p95 (ms) | overall | 7968 | 8792 | +824 |
| Latency p95 (ms) | single | 7095 | 7222 | +127 |
| Latency p95 (ms) | trap | 8403 | 8794 | +391 |
| Latency p95 (ms) | multi | 7551 | 8561 | +1010 |
| Latency p95 (ms) | unanswerable | 1306 | 1532 | +226 |
