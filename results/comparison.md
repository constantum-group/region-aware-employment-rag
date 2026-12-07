# Comparison: baseline and fixed on the test set

| | A: baseline | B: fixed |
|---|---|---|
| Version | `baseline` | `fixed` |
| Set | `test` | `test` |
| Git commit | `325e8fe` | `1c6ed61` |
| Started | `2026-12-05T15:12:31.508939Z` | `2026-12-06T11:52:51.428218Z` |
| Finished | `2026-12-05T15:15:45.351949Z` | `2026-12-06T11:56:20.610548Z` |
| Forced | `false` | `false` |

| Metric | Group | A: baseline | B: fixed | Delta |
|---|---|---:|---:|---:|
| Questions | overall | 40 | 40 | — |
| Questions | single | 15 | 15 | — |
| Questions | trap | 10 | 10 | — |
| Questions | multi | 8 | 8 | — |
| Questions | unanswerable | 7 | 7 | — |
| Hit@4 (page) | overall | 0.970 (32/33) | 1.000 (33/33) | +0.030 |
| Hit@4 (page) | single | 1.000 (15/15) | 1.000 (15/15) | +0.000 |
| Hit@4 (page) | trap | 1.000 (10/10) | 1.000 (10/10) | +0.000 |
| Hit@4 (page) | multi | 0.875 (7/8) | 1.000 (8/8) | +0.125 |
| Hit@4 (section) | overall | 0.970 (32/33) | 0.939 (31/33) | -0.030 |
| Hit@4 (section) | single | 1.000 (15/15) | 0.867 (13/15) | -0.133 |
| Hit@4 (section) | trap | 1.000 (10/10) | 1.000 (10/10) | +0.000 |
| Hit@4 (section) | multi | 0.875 (7/8) | 1.000 (8/8) | +0.125 |
| All gold sections@4 | overall | 0.875 (7/8) | 0.875 (7/8) | +0.000 |
| All gold sections@4 | multi | 0.875 (7/8) | 0.875 (7/8) | +0.000 |
| Correctness (mean) | overall | 0.712 (33) | 0.833 (33) | +0.121 |
| Correctness (mean) | single | 0.967 (15) | 0.833 (15) | -0.133 |
| Correctness (mean) | trap | 0.350 (10) | 0.850 (10) | +0.500 |
| Correctness (mean) | multi | 0.688 (8) | 0.812 (8) | +0.125 |
| Correct / partial / wrong | overall | 21 / 5 / 7 | 25 / 5 / 3 | — |
| Correct / partial / wrong | single | 14 / 1 / 0 | 12 / 1 / 2 | — |
| Correct / partial / wrong | trap | 3 / 1 / 6 | 8 / 1 / 1 | — |
| Correct / partial / wrong | multi | 4 / 3 / 1 | 5 / 3 / 0 | — |
| Correct refusals | overall | 0.000 (0/7) | 1.000 (7/7) | +1.000 |
| Correct refusals | unanswerable | 0.000 (0/7) | 1.000 (7/7) | +1.000 |
| Refused / hedged / answered (unanswerable) | overall | 0 / 4 / 3 | 7 / 0 / 0 | — |
| Refused / hedged / answered (unanswerable) | unanswerable | 0 / 4 / 3 | 7 / 0 / 0 | — |
| False refusals | overall | 0.000 (0/33) | 0.061 (2/33) | +0.061 |
| False refusals | single | 0.000 (0/15) | 0.067 (1/15) | +0.067 |
| False refusals | trap | 0.000 (0/10) | 0.100 (1/10) | +0.100 |
| False refusals | multi | 0.000 (0/8) | 0.000 (0/8) | +0.000 |
| Wrong-region answers | overall | 0.500 (5/10) | 0.000 (0/10) | -0.500 |
| Wrong-region answers | trap | 0.500 (5/10) | 0.000 (0/10) | -0.500 |
| Other-region sources (mean) | overall | 1.700 (10) | 0.000 (10) | -1.700 |
| Other-region sources (mean) | trap | 1.700 (10) | 0.000 (10) | -1.700 |
| Faithfulness (mean) | overall | 0.721 (33) | 0.799 (33) | +0.079 |
| Faithfulness (mean) | single | 0.772 (15) | 0.809 (15) | +0.037 |
| Faithfulness (mean) | trap | 0.653 (10) | 0.804 (10) | +0.151 |
| Faithfulness (mean) | multi | 0.709 (8) | 0.775 (8) | +0.066 |
| No faithfulness value | overall | 0 | 0 | — |
| No faithfulness value | single | 0 | 0 | — |
| No faithfulness value | trap | 0 | 0 | — |
| No faithfulness value | multi | 0 | 0 | — |
| Answers with a citation | overall | 0.000 (0/33) | 0.970 (32/33) | +0.970 |
| Answers with a citation | single | 0.000 (0/15) | 0.933 (14/15) | +0.933 |
| Answers with a citation | trap | 0.000 (0/10) | 1.000 (10/10) | +1.000 |
| Answers with a citation | multi | 0.000 (0/8) | 1.000 (8/8) | +1.000 |
| Supported citations | overall | none judged | 0.798 (182/228) | — |
| Supported citations | single | none judged | 0.857 (54/63) | — |
| Supported citations | trap | none judged | 0.844 (65/77) | — |
| Supported citations | multi | none judged | 0.716 (63/88) | — |
| Cost per question (mean, USD) | overall | $0.000877 | $0.000808 | -0.000069 |
| Cost per question (mean, USD) | single | $0.000714 | $0.000736 | +0.000023 |
| Cost per question (mean, USD) | trap | $0.001020 | $0.000951 | -0.000069 |
| Cost per question (mean, USD) | multi | $0.001017 | $0.001165 | +0.000148 |
| Cost per question (mean, USD) | unanswerable | $0.000866 | $0.000352 | -0.000513 |
| Latency p50 (ms) | overall | 4721 | 5258 | +537 |
| Latency p50 (ms) | single | 2898 | 4702 | +1804 |
| Latency p50 (ms) | trap | 5462 | 6142 | +680 |
| Latency p50 (ms) | multi | 4721 | 8499 | +3778 |
| Latency p50 (ms) | unanswerable | 6662 | 1328 | -5334 |
| Latency p95 (ms) | overall | 7878 | 9489 | +1611 |
| Latency p95 (ms) | single | 4990 | 6748 | +1758 |
| Latency p95 (ms) | trap | 10463 | 9046 | -1417 |
| Latency p95 (ms) | multi | 9071 | 10107 | +1036 |
| Latency p95 (ms) | unanswerable | 7474 | 2168 | -5306 |
