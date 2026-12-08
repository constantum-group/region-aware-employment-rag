# Comparison: baseline and fixed on the test-v2 set

| | A: baseline | B: fixed |
|---|---|---|
| Version | `baseline` | `fixed` |
| Set | `test-v2` | `test-v2` |
| Git commit | `17e39d3` | `17e39d3` |
| Started | `2026-12-08T20:14:11.207870Z` | `2026-12-08T20:34:28.468858Z` |
| Finished | `2026-12-08T20:18:09.935496Z` | `2026-12-08T20:38:20.229768Z` |
| Forced | `false` | `false` |

| Metric | Group | A: baseline | B: fixed | Delta |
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
| Correctness (mean) | overall | 0.712 (33) | 0.848 (33) | +0.136 |
| Correctness (mean) | single | 0.900 (15) | 0.900 (15) | +0.000 |
| Correctness (mean) | trap | 0.400 (10) | 0.800 (10) | +0.400 |
| Correctness (mean) | multi | 0.750 (8) | 0.812 (8) | +0.062 |
| Correct / partial / wrong | overall | 22 / 3 / 8 | 24 / 8 / 1 | — |
| Correct / partial / wrong | single | 13 / 1 / 1 | 12 / 3 / 0 | — |
| Correct / partial / wrong | trap | 3 / 2 / 5 | 7 / 2 / 1 | — |
| Correct / partial / wrong | multi | 6 / 0 / 2 | 5 / 3 / 0 | — |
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
| Faithfulness (mean) | overall | 0.700 (33) | 0.757 (33) | +0.057 |
| Faithfulness (mean) | single | 0.769 (15) | 0.700 (15) | -0.069 |
| Faithfulness (mean) | trap | 0.609 (10) | 0.718 (10) | +0.109 |
| Faithfulness (mean) | multi | 0.684 (8) | 0.911 (8) | +0.227 |
| No faithfulness value | overall | 0 | 0 | — |
| No faithfulness value | single | 0 | 0 | — |
| No faithfulness value | trap | 0 | 0 | — |
| No faithfulness value | multi | 0 | 0 | — |
| Answers with a citation | overall | 0.000 (0/33) | 1.000 (33/33) | +1.000 |
| Answers with a citation | single | 0.000 (0/15) | 1.000 (15/15) | +1.000 |
| Answers with a citation | trap | 0.000 (0/10) | 1.000 (10/10) | +1.000 |
| Answers with a citation | multi | 0.000 (0/8) | 1.000 (8/8) | +1.000 |
| Supported citations | overall | none judged | 0.810 (158/195) | — |
| Supported citations | single | none judged | 0.854 (41/48) | — |
| Supported citations | trap | none judged | 0.726 (61/84) | — |
| Supported citations | multi | none judged | 0.889 (56/63) | — |
| Cost per question (mean, USD) | overall | $0.000909 | $0.000779 | -0.000129 |
| Cost per question (mean, USD) | single | $0.000729 | $0.000702 | -0.000027 |
| Cost per question (mean, USD) | trap | $0.001163 | $0.001042 | -0.000121 |
| Cost per question (mean, USD) | multi | $0.001009 | $0.000995 | -0.000015 |
| Cost per question (mean, USD) | unanswerable | $0.000816 | $0.000325 | -0.000491 |
| Latency p50 (ms) | overall | 5750 | 5696 | -54 |
| Latency p50 (ms) | single | 3703 | 4793 | +1090 |
| Latency p50 (ms) | trap | 7441 | 8034 | +593 |
| Latency p50 (ms) | multi | 6310 | 7595 | +1285 |
| Latency p50 (ms) | unanswerable | 6303 | 1982 | -4321 |
| Latency p95 (ms) | overall | 10052 | 9328 | -724 |
| Latency p95 (ms) | single | 6790 | 7287 | +497 |
| Latency p95 (ms) | trap | 11040 | 9438 | -1602 |
| Latency p95 (ms) | multi | 9476 | 9467 | -9 |
| Latency p95 (ms) | unanswerable | 8292 | 2292 | -6000 |
| First words p50 (ms) | overall | 4142 | 5246 | +1104 |
| First words p50 (ms) | single | 2693 | 4368 | +1675 |
| First words p50 (ms) | trap | 5050 | 7138 | +2088 |
| First words p50 (ms) | multi | 4476 | 6802 | +2326 |
| First words p50 (ms) | unanswerable | 4096 | 1933 | -2163 |
| First words p95 (ms) | overall | 7080 | 8280 | +1200 |
| First words p95 (ms) | single | 4485 | 6840 | +2355 |
| First words p95 (ms) | trap | 8348 | 8282 | -66 |
| First words p95 (ms) | multi | 6333 | 8328 | +1995 |
| First words p95 (ms) | unanswerable | 5121 | 2256 | -2865 |
