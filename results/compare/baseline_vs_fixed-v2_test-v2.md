# Comparison: baseline and fixed-v2 on the test-v2 set

| | A: baseline | B: fixed-v2 |
|---|---|---|
| Version | `baseline` | `fixed-v2` |
| Set | `test-v2` | `test-v2` |
| Git commit | `17e39d3` | `17e39d3` |
| Started | `2026-12-08T20:14:11.207870Z` | `2026-12-08T20:56:16.219903Z` |
| Finished | `2026-12-08T20:18:09.935496Z` | `2026-12-08T20:58:03.037162Z` |
| Forced | `false` | `false` |

| Metric | Group | A: baseline | B: fixed-v2 | Delta |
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
| Hit@4 (section) | overall | 0.970 (32/33) | 1.000 (33/33) | +0.030 |
| Hit@4 (section) | single | 1.000 (15/15) | 1.000 (15/15) | +0.000 |
| Hit@4 (section) | trap | 1.000 (10/10) | 1.000 (10/10) | +0.000 |
| Hit@4 (section) | multi | 0.875 (7/8) | 1.000 (8/8) | +0.125 |
| All gold sections@4 | overall | 0.875 (7/8) | 0.875 (7/8) | +0.000 |
| All gold sections@4 | multi | 0.875 (7/8) | 0.875 (7/8) | +0.000 |
| Correctness (mean) | overall | 0.712 (33) | 0.758 (33) | +0.045 |
| Correctness (mean) | single | 0.900 (15) | 0.833 (15) | -0.067 |
| Correctness (mean) | trap | 0.400 (10) | 0.550 (10) | +0.150 |
| Correctness (mean) | multi | 0.750 (8) | 0.875 (8) | +0.125 |
| Correct / partial / wrong | overall | 22 / 3 / 8 | 23 / 4 / 6 | — |
| Correct / partial / wrong | single | 13 / 1 / 1 | 12 / 1 / 2 | — |
| Correct / partial / wrong | trap | 3 / 2 / 5 | 4 / 3 / 3 | — |
| Correct / partial / wrong | multi | 6 / 0 / 2 | 7 / 0 / 1 | — |
| Correct refusals | overall | 0.000 (0/7) | 1.000 (7/7) | +1.000 |
| Correct refusals | unanswerable | 0.000 (0/7) | 1.000 (7/7) | +1.000 |
| Refused / hedged / answered (unanswerable) | overall | 0 / 7 / 0 | 7 / 0 / 0 | — |
| Refused / hedged / answered (unanswerable) | unanswerable | 0 / 7 / 0 | 7 / 0 / 0 | — |
| False refusals | overall | 0.000 (0/33) | 0.000 (0/33) | +0.000 |
| False refusals | single | 0.000 (0/15) | 0.000 (0/15) | +0.000 |
| False refusals | trap | 0.000 (0/10) | 0.000 (0/10) | +0.000 |
| False refusals | multi | 0.000 (0/8) | 0.000 (0/8) | +0.000 |
| Wrong-region answers | overall | 0.400 (4/10) | 0.000 (0/10) | -0.400 |
| Wrong-region answers | trap | 0.400 (4/10) | 0.000 (0/10) | -0.400 |
| Other-region sources (mean) | overall | 2.000 (10) | 0.000 (10) | -2.000 |
| Other-region sources (mean) | trap | 2.000 (10) | 0.000 (10) | -2.000 |
| Faithfulness (mean) | overall | 0.700 (33) | 0.784 (33) | +0.085 |
| Faithfulness (mean) | single | 0.769 (15) | 0.807 (15) | +0.039 |
| Faithfulness (mean) | trap | 0.609 (10) | 0.677 (10) | +0.068 |
| Faithfulness (mean) | multi | 0.684 (8) | 0.875 (8) | +0.191 |
| No faithfulness value | overall | 0 | 0 | — |
| No faithfulness value | single | 0 | 0 | — |
| No faithfulness value | trap | 0 | 0 | — |
| No faithfulness value | multi | 0 | 0 | — |
| Answers with a citation | overall | 0.000 (0/33) | 1.000 (33/33) | +1.000 |
| Answers with a citation | single | 0.000 (0/15) | 1.000 (15/15) | +1.000 |
| Answers with a citation | trap | 0.000 (0/10) | 1.000 (10/10) | +1.000 |
| Answers with a citation | multi | 0.000 (0/8) | 1.000 (8/8) | +1.000 |
| Supported citations | overall | none judged | 0.853 (180/211) | — |
| Supported citations | single | none judged | 0.882 (60/68) | — |
| Supported citations | trap | none judged | 0.779 (60/77) | — |
| Supported citations | multi | none judged | 0.909 (60/66) | — |
| Cost per question (mean, USD) | overall | $0.000909 | $0.007701 | +0.006792 |
| Cost per question (mean, USD) | single | $0.000729 | $0.007523 | +0.006795 |
| Cost per question (mean, USD) | trap | $0.001163 | $0.008552 | +0.007389 |
| Cost per question (mean, USD) | multi | $0.001009 | $0.009113 | +0.008104 |
| Cost per question (mean, USD) | unanswerable | $0.000816 | $0.005250 | +0.004434 |
| Latency p50 (ms) | overall | 5750 | 2620 | -3130 |
| Latency p50 (ms) | single | 3703 | 2615 | -1088 |
| Latency p50 (ms) | trap | 7441 | 3363 | -4078 |
| Latency p50 (ms) | multi | 6310 | 3191 | -3119 |
| Latency p50 (ms) | unanswerable | 6303 | 1666 | -4637 |
| Latency p95 (ms) | overall | 10052 | 4079 | -5973 |
| Latency p95 (ms) | single | 6790 | 3156 | -3634 |
| Latency p95 (ms) | trap | 11040 | 3929 | -7111 |
| Latency p95 (ms) | multi | 9476 | 4566 | -4910 |
| Latency p95 (ms) | unanswerable | 8292 | 1797 | -6495 |
| First words p50 (ms) | overall | 4142 | 1516 | -2626 |
| First words p50 (ms) | single | 2693 | 1556 | -1137 |
| First words p50 (ms) | trap | 5050 | 1358 | -3692 |
| First words p50 (ms) | multi | 4476 | 1438 | -3038 |
| First words p50 (ms) | unanswerable | 4096 | 1509 | -2587 |
| First words p95 (ms) | overall | 7080 | 1869 | -5211 |
| First words p95 (ms) | single | 4485 | 1873 | -2612 |
| First words p95 (ms) | trap | 8348 | 1852 | -6496 |
| First words p95 (ms) | multi | 6333 | 1984 | -4349 |
| First words p95 (ms) | unanswerable | 5121 | 1728 | -3393 |
