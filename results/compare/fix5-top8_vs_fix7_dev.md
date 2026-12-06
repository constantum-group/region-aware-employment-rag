# Comparison: fix5-top8 and fix7 on the dev set

| | A: fix5-top8 | B: fix7 |
|---|---|---|
| Version | `fix5-top8` | `fix7` |
| Set | `dev` | `dev` |
| Git commit | `15e38c7` | `1c07c47` |
| Started | `2026-12-06T10:47:08.593013Z` | `2026-12-06T11:36:47.741270Z` |
| Finished | `2026-12-06T10:49:57.087204Z` | `2026-12-06T11:39:54.364430Z` |
| Forced | `true` | `true` |

| Metric | Group | A: fix5-top8 | B: fix7 | Delta |
|---|---|---:|---:|---:|
| Questions | overall | 35 | 35 | — |
| Questions | single | 12 | 12 | — |
| Questions | trap | 9 | 9 | — |
| Questions | multi | 7 | 7 | — |
| Questions | unanswerable | 7 | 7 | — |
| Hit@4 (page) | overall | 1.000 (28/28) | 1.000 (28/28) | +0.000 |
| Hit@4 (page) | single | 1.000 (12/12) | 1.000 (12/12) | +0.000 |
| Hit@4 (page) | trap | 1.000 (9/9) | 1.000 (9/9) | +0.000 |
| Hit@4 (page) | multi | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| Hit@4 (section) | overall | 0.964 (27/28) | 0.964 (27/28) | +0.000 |
| Hit@4 (section) | single | 0.917 (11/12) | 0.917 (11/12) | +0.000 |
| Hit@4 (section) | trap | 1.000 (9/9) | 1.000 (9/9) | +0.000 |
| Hit@4 (section) | multi | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| All gold sections@4 | overall | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| All gold sections@4 | multi | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| Correctness (mean) | overall | 0.839 (28) | 0.821 (28) | -0.018 |
| Correctness (mean) | single | 0.875 (12) | 0.792 (12) | -0.083 |
| Correctness (mean) | trap | 0.722 (9) | 0.833 (9) | +0.111 |
| Correctness (mean) | multi | 0.929 (7) | 0.857 (7) | -0.071 |
| Correct / partial / wrong | overall | 21 / 5 / 2 | 22 / 2 / 4 | — |
| Correct / partial / wrong | single | 10 / 1 / 1 | 9 / 1 / 2 | — |
| Correct / partial / wrong | trap | 5 / 3 / 1 | 7 / 1 / 1 | — |
| Correct / partial / wrong | multi | 6 / 1 / 0 | 6 / 0 / 1 | — |
| Correct refusals | overall | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| Correct refusals | unanswerable | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| Refused / hedged / answered (unanswerable) | overall | 7 / 0 / 0 | 7 / 0 / 0 | — |
| Refused / hedged / answered (unanswerable) | unanswerable | 7 / 0 / 0 | 7 / 0 / 0 | — |
| False refusals | overall | 0.036 (1/28) | 0.036 (1/28) | +0.000 |
| False refusals | single | 0.083 (1/12) | 0.083 (1/12) | +0.000 |
| False refusals | trap | 0.000 (0/9) | 0.000 (0/9) | +0.000 |
| False refusals | multi | 0.000 (0/7) | 0.000 (0/7) | +0.000 |
| Wrong-region answers | overall | 0.111 (1/9) | 0.000 (0/9) | -0.111 |
| Wrong-region answers | trap | 0.111 (1/9) | 0.000 (0/9) | -0.111 |
| Other-region sources (mean) | overall | 0.000 (9) | 0.000 (9) | +0.000 |
| Other-region sources (mean) | trap | 0.000 (9) | 0.000 (9) | +0.000 |
| Faithfulness (mean) | overall | 0.836 (28) | 0.841 (28) | +0.005 |
| Faithfulness (mean) | single | 0.830 (12) | 0.816 (12) | -0.014 |
| Faithfulness (mean) | trap | 0.906 (9) | 0.906 (9) | +0.000 |
| Faithfulness (mean) | multi | 0.756 (7) | 0.802 (7) | +0.046 |
| No faithfulness value | overall | 0 | 0 | — |
| No faithfulness value | single | 0 | 0 | — |
| No faithfulness value | trap | 0 | 0 | — |
| No faithfulness value | multi | 0 | 0 | — |
| Answers with a citation | overall | 0.964 (27/28) | 0.964 (27/28) | +0.000 |
| Answers with a citation | single | 0.917 (11/12) | 0.917 (11/12) | +0.000 |
| Answers with a citation | trap | 1.000 (9/9) | 1.000 (9/9) | +0.000 |
| Answers with a citation | multi | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| Supported citations | overall | 0.856 (154/180) | 0.819 (185/226) | -0.037 |
| Supported citations | single | 0.978 (44/45) | 0.870 (60/69) | -0.108 |
| Supported citations | trap | 0.805 (66/82) | 0.748 (77/103) | -0.057 |
| Supported citations | multi | 0.830 (44/53) | 0.889 (48/54) | +0.059 |
| Cost per question (mean, USD) | overall | $0.000732 | $0.000802 | +0.000070 |
| Cost per question (mean, USD) | single | $0.000664 | $0.000768 | +0.000104 |
| Cost per question (mean, USD) | trap | $0.001035 | $0.001132 | +0.000097 |
| Cost per question (mean, USD) | multi | $0.000892 | $0.000922 | +0.000030 |
| Cost per question (mean, USD) | unanswerable | $0.000300 | $0.000314 | +0.000014 |
| Latency p50 (ms) | overall | 5037 | 5793 | +756 |
| Latency p50 (ms) | single | 4295 | 5484 | +1189 |
| Latency p50 (ms) | trap | 6399 | 7736 | +1337 |
| Latency p50 (ms) | multi | 5897 | 6115 | +218 |
| Latency p50 (ms) | unanswerable | 1257 | 1372 | +115 |
| Latency p95 (ms) | overall | 8492 | 8473 | -19 |
| Latency p95 (ms) | single | 6135 | 7223 | +1088 |
| Latency p95 (ms) | trap | 9895 | 10315 | +420 |
| Latency p95 (ms) | multi | 7705 | 7374 | -331 |
| Latency p95 (ms) | unanswerable | 1748 | 1518 | -230 |
