# Comparison: fix9b and fix10 on the dev set

| | A: fix9b | B: fix10 |
|---|---|---|
| Version | `fix9b` | `fix10` |
| Set | `dev` | `dev` |
| Git commit | `bd5aa6c` | `bd5aa6c` |
| Started | `2026-12-08T17:39:07.136551Z` | `2026-12-08T17:51:39.821197Z` |
| Finished | `2026-12-08T17:40:26.145213Z` | `2026-12-08T17:53:01.919092Z` |
| Forced | `true` | `true` |

| Metric | Group | A: fix9b | B: fix10 | Delta |
|---|---|---:|---:|---:|
| Questions | overall | 34 | 34 | — |
| Questions | single | 12 | 12 | — |
| Questions | trap | 8 | 8 | — |
| Questions | multi | 7 | 7 | — |
| Questions | unanswerable | 7 | 7 | — |
| Hit@4 (page) | overall | 1.000 (27/27) | 1.000 (27/27) | +0.000 |
| Hit@4 (page) | single | 1.000 (12/12) | 1.000 (12/12) | +0.000 |
| Hit@4 (page) | trap | 1.000 (8/8) | 1.000 (8/8) | +0.000 |
| Hit@4 (page) | multi | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| Hit@4 (section) | overall | 0.963 (26/27) | 1.000 (27/27) | +0.037 |
| Hit@4 (section) | single | 0.917 (11/12) | 1.000 (12/12) | +0.083 |
| Hit@4 (section) | trap | 1.000 (8/8) | 1.000 (8/8) | +0.000 |
| Hit@4 (section) | multi | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| All gold sections@4 | overall | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| All gold sections@4 | multi | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| Correctness (mean) | overall | 0.852 (27) | 0.963 (27) | +0.111 |
| Correctness (mean) | single | 0.875 (12) | 1.000 (12) | +0.125 |
| Correctness (mean) | trap | 0.750 (8) | 0.875 (8) | +0.125 |
| Correctness (mean) | multi | 0.929 (7) | 1.000 (7) | +0.071 |
| Correct / partial / wrong | overall | 21 / 4 / 2 | 25 / 2 / 0 | — |
| Correct / partial / wrong | single | 10 / 1 / 1 | 12 / 0 / 0 | — |
| Correct / partial / wrong | trap | 5 / 2 / 1 | 6 / 2 / 0 | — |
| Correct / partial / wrong | multi | 6 / 1 / 0 | 7 / 0 / 0 | — |
| Correct refusals | overall | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| Correct refusals | unanswerable | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| Refused / hedged / answered (unanswerable) | overall | 7 / 0 / 0 | 7 / 0 / 0 | — |
| Refused / hedged / answered (unanswerable) | unanswerable | 7 / 0 / 0 | 7 / 0 / 0 | — |
| False refusals | overall | 0.037 (1/27) | 0.000 (0/27) | -0.037 |
| False refusals | single | 0.083 (1/12) | 0.000 (0/12) | -0.083 |
| False refusals | trap | 0.000 (0/8) | 0.000 (0/8) | +0.000 |
| False refusals | multi | 0.000 (0/7) | 0.000 (0/7) | +0.000 |
| Wrong-region answers | overall | 0.000 (0/8) | 0.000 (0/8) | +0.000 |
| Wrong-region answers | trap | 0.000 (0/8) | 0.000 (0/8) | +0.000 |
| Other-region sources (mean) | overall | 0.000 (8) | 0.000 (8) | +0.000 |
| Other-region sources (mean) | trap | 0.000 (8) | 0.000 (8) | +0.000 |
| Faithfulness (mean) | overall | 0.855 (27) | 0.838 (27) | -0.017 |
| Faithfulness (mean) | single | 0.848 (12) | 0.840 (12) | -0.008 |
| Faithfulness (mean) | trap | 0.854 (8) | 0.857 (8) | +0.003 |
| Faithfulness (mean) | multi | 0.869 (7) | 0.814 (7) | -0.055 |
| No faithfulness value | overall | 0 | 0 | — |
| No faithfulness value | single | 0 | 0 | — |
| No faithfulness value | trap | 0 | 0 | — |
| No faithfulness value | multi | 0 | 0 | — |
| Answers with a citation | overall | 0.963 (26/27) | 1.000 (27/27) | +0.037 |
| Answers with a citation | single | 0.917 (11/12) | 1.000 (12/12) | +0.083 |
| Answers with a citation | trap | 1.000 (8/8) | 1.000 (8/8) | +0.000 |
| Answers with a citation | multi | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| Supported citations | overall | 0.876 (183/209) | 0.865 (193/223) | -0.010 |
| Supported citations | single | 0.918 (67/73) | 0.895 (77/86) | -0.022 |
| Supported citations | trap | 0.823 (65/79) | 0.787 (59/75) | -0.036 |
| Supported citations | multi | 0.895 (51/57) | 0.919 (57/62) | +0.025 |
| Cost per question (mean, USD) | overall | $0.007565 | $0.007585 | +0.000020 |
| Cost per question (mean, USD) | single | $0.007287 | $0.007568 | +0.000281 |
| Cost per question (mean, USD) | trap | $0.009426 | $0.009030 | -0.000396 |
| Cost per question (mean, USD) | multi | $0.008291 | $0.008367 | +0.000076 |
| Cost per question (mean, USD) | unanswerable | $0.005189 | $0.005180 | -0.000009 |
| Latency p50 (ms) | overall | 2219 | 2636 | +417 |
| Latency p50 (ms) | single | 2191 | 2725 | +534 |
| Latency p50 (ms) | trap | 3068 | 2952 | -116 |
| Latency p50 (ms) | multi | 2502 | 2860 | +358 |
| Latency p50 (ms) | unanswerable | 1217 | 1239 | +22 |
| Latency p95 (ms) | overall | 3847 | 3719 | -128 |
| Latency p95 (ms) | single | 3231 | 3458 | +227 |
| Latency p95 (ms) | trap | 4037 | 3734 | -303 |
| Latency p95 (ms) | multi | 3771 | 3592 | -179 |
| Latency p95 (ms) | unanswerable | 1348 | 1310 | -38 |
| First words p50 (ms) | overall | 1148 | 1130 | -18 |
| First words p50 (ms) | single | 1162 | 1136 | -26 |
| First words p50 (ms) | trap | 1095 | 1086 | -9 |
| First words p50 (ms) | multi | 1160 | 1036 | -124 |
| First words p50 (ms) | unanswerable | 1136 | 1157 | +21 |
| First words p95 (ms) | overall | 1373 | 1482 | +109 |
| First words p95 (ms) | single | 1397 | 1483 | +86 |
| First words p95 (ms) | trap | 1406 | 1532 | +126 |
| First words p95 (ms) | multi | 1234 | 1221 | -13 |
| First words p95 (ms) | unanswerable | 1266 | 1240 | -26 |
