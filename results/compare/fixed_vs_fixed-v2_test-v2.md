# Comparison: fixed and fixed-v2 on the test-v2 set

| | A: fixed | B: fixed-v2 |
|---|---|---|
| Version | `fixed` | `fixed-v2` |
| Set | `test-v2` | `test-v2` |
| Git commit | `17e39d3` | `17e39d3` |
| Started | `2026-12-08T20:34:28.468858Z` | `2026-12-08T20:56:16.219903Z` |
| Finished | `2026-12-08T20:38:20.229768Z` | `2026-12-08T20:58:03.037162Z` |
| Forced | `false` | `false` |

| Metric | Group | A: fixed | B: fixed-v2 | Delta |
|---|---|---:|---:|---:|
| Questions | overall | 40 | 40 | — |
| Questions | single | 15 | 15 | — |
| Questions | trap | 10 | 10 | — |
| Questions | multi | 8 | 8 | — |
| Questions | unanswerable | 7 | 7 | — |
| Hit@4 (page) | overall | 1.000 (33/33) | 1.000 (33/33) | +0.000 |
| Hit@4 (page) | single | 1.000 (15/15) | 1.000 (15/15) | +0.000 |
| Hit@4 (page) | trap | 1.000 (10/10) | 1.000 (10/10) | +0.000 |
| Hit@4 (page) | multi | 1.000 (8/8) | 1.000 (8/8) | +0.000 |
| Hit@4 (section) | overall | 1.000 (33/33) | 1.000 (33/33) | +0.000 |
| Hit@4 (section) | single | 1.000 (15/15) | 1.000 (15/15) | +0.000 |
| Hit@4 (section) | trap | 1.000 (10/10) | 1.000 (10/10) | +0.000 |
| Hit@4 (section) | multi | 1.000 (8/8) | 1.000 (8/8) | +0.000 |
| All gold sections@4 | overall | 0.875 (7/8) | 0.875 (7/8) | +0.000 |
| All gold sections@4 | multi | 0.875 (7/8) | 0.875 (7/8) | +0.000 |
| Correctness (mean) | overall | 0.848 (33) | 0.758 (33) | -0.091 |
| Correctness (mean) | single | 0.900 (15) | 0.833 (15) | -0.067 |
| Correctness (mean) | trap | 0.800 (10) | 0.550 (10) | -0.250 |
| Correctness (mean) | multi | 0.812 (8) | 0.875 (8) | +0.062 |
| Correct / partial / wrong | overall | 24 / 8 / 1 | 23 / 4 / 6 | — |
| Correct / partial / wrong | single | 12 / 3 / 0 | 12 / 1 / 2 | — |
| Correct / partial / wrong | trap | 7 / 2 / 1 | 4 / 3 / 3 | — |
| Correct / partial / wrong | multi | 5 / 3 / 0 | 7 / 0 / 1 | — |
| Correct refusals | overall | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| Correct refusals | unanswerable | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| Refused / hedged / answered (unanswerable) | overall | 7 / 0 / 0 | 7 / 0 / 0 | — |
| Refused / hedged / answered (unanswerable) | unanswerable | 7 / 0 / 0 | 7 / 0 / 0 | — |
| False refusals | overall | 0.000 (0/33) | 0.000 (0/33) | +0.000 |
| False refusals | single | 0.000 (0/15) | 0.000 (0/15) | +0.000 |
| False refusals | trap | 0.000 (0/10) | 0.000 (0/10) | +0.000 |
| False refusals | multi | 0.000 (0/8) | 0.000 (0/8) | +0.000 |
| Wrong-region answers | overall | 0.000 (0/10) | 0.000 (0/10) | +0.000 |
| Wrong-region answers | trap | 0.000 (0/10) | 0.000 (0/10) | +0.000 |
| Other-region sources (mean) | overall | 0.000 (10) | 0.000 (10) | +0.000 |
| Other-region sources (mean) | trap | 0.000 (10) | 0.000 (10) | +0.000 |
| Faithfulness (mean) | overall | 0.757 (33) | 0.784 (33) | +0.028 |
| Faithfulness (mean) | single | 0.700 (15) | 0.807 (15) | +0.107 |
| Faithfulness (mean) | trap | 0.718 (10) | 0.677 (10) | -0.041 |
| Faithfulness (mean) | multi | 0.911 (8) | 0.875 (8) | -0.036 |
| No faithfulness value | overall | 0 | 0 | — |
| No faithfulness value | single | 0 | 0 | — |
| No faithfulness value | trap | 0 | 0 | — |
| No faithfulness value | multi | 0 | 0 | — |
| Answers with a citation | overall | 1.000 (33/33) | 1.000 (33/33) | +0.000 |
| Answers with a citation | single | 1.000 (15/15) | 1.000 (15/15) | +0.000 |
| Answers with a citation | trap | 1.000 (10/10) | 1.000 (10/10) | +0.000 |
| Answers with a citation | multi | 1.000 (8/8) | 1.000 (8/8) | +0.000 |
| Supported citations | overall | 0.810 (158/195) | 0.853 (180/211) | +0.043 |
| Supported citations | single | 0.854 (41/48) | 0.882 (60/68) | +0.028 |
| Supported citations | trap | 0.726 (61/84) | 0.779 (60/77) | +0.053 |
| Supported citations | multi | 0.889 (56/63) | 0.909 (60/66) | +0.020 |
| Cost per question (mean, USD) | overall | $0.000779 | $0.007701 | +0.006921 |
| Cost per question (mean, USD) | single | $0.000702 | $0.007523 | +0.006822 |
| Cost per question (mean, USD) | trap | $0.001042 | $0.008552 | +0.007510 |
| Cost per question (mean, USD) | multi | $0.000995 | $0.009113 | +0.008118 |
| Cost per question (mean, USD) | unanswerable | $0.000325 | $0.005250 | +0.004926 |
| Latency p50 (ms) | overall | 5696 | 2620 | -3076 |
| Latency p50 (ms) | single | 4793 | 2615 | -2178 |
| Latency p50 (ms) | trap | 8034 | 3363 | -4671 |
| Latency p50 (ms) | multi | 7595 | 3191 | -4404 |
| Latency p50 (ms) | unanswerable | 1982 | 1666 | -316 |
| Latency p95 (ms) | overall | 9328 | 4079 | -5249 |
| Latency p95 (ms) | single | 7287 | 3156 | -4131 |
| Latency p95 (ms) | trap | 9438 | 3929 | -5509 |
| Latency p95 (ms) | multi | 9467 | 4566 | -4901 |
| Latency p95 (ms) | unanswerable | 2292 | 1797 | -495 |
| First words p50 (ms) | overall | 5246 | 1516 | -3730 |
| First words p50 (ms) | single | 4368 | 1556 | -2812 |
| First words p50 (ms) | trap | 7138 | 1358 | -5780 |
| First words p50 (ms) | multi | 6802 | 1438 | -5364 |
| First words p50 (ms) | unanswerable | 1933 | 1509 | -424 |
| First words p95 (ms) | overall | 8280 | 1869 | -6411 |
| First words p95 (ms) | single | 6840 | 1873 | -4967 |
| First words p95 (ms) | trap | 8282 | 1852 | -6430 |
| First words p95 (ms) | multi | 8328 | 1984 | -6344 |
| First words p95 (ms) | unanswerable | 2256 | 1728 | -528 |
