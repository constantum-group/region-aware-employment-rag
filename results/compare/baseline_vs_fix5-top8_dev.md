# Comparison: baseline and fix5-top8 on the dev set

| | A: baseline | B: fix5-top8 |
|---|---|---|
| Version | `baseline` | `fix5-top8` |
| Set | `dev` | `dev` |
| Git commit | `15e38c7` | `15e38c7` |
| Started | `2026-12-06T10:03:34.896167Z` | `2026-12-06T10:47:08.593013Z` |
| Finished | `2026-12-06T10:06:34.410230Z` | `2026-12-06T10:49:57.087204Z` |
| Forced | `true` | `true` |

| Metric | Group | A: baseline | B: fix5-top8 | Delta |
|---|---|---:|---:|---:|
| Questions | overall | 35 | 35 | — |
| Questions | single | 12 | 12 | — |
| Questions | trap | 9 | 9 | — |
| Questions | multi | 7 | 7 | — |
| Questions | unanswerable | 7 | 7 | — |
| Hit@4 (page) | overall | 0.964 (27/28) | 1.000 (28/28) | +0.036 |
| Hit@4 (page) | single | 1.000 (12/12) | 1.000 (12/12) | +0.000 |
| Hit@4 (page) | trap | 0.889 (8/9) | 1.000 (9/9) | +0.111 |
| Hit@4 (page) | multi | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| Hit@4 (section) | overall | 0.929 (26/28) | 0.964 (27/28) | +0.036 |
| Hit@4 (section) | single | 0.917 (11/12) | 0.917 (11/12) | +0.000 |
| Hit@4 (section) | trap | 0.889 (8/9) | 1.000 (9/9) | +0.111 |
| Hit@4 (section) | multi | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| All gold sections@4 | overall | 0.857 (6/7) | 1.000 (7/7) | +0.143 |
| All gold sections@4 | multi | 0.857 (6/7) | 1.000 (7/7) | +0.143 |
| Correctness (mean) | overall | 0.768 (28) | 0.839 (28) | +0.071 |
| Correctness (mean) | single | 0.958 (12) | 0.875 (12) | -0.083 |
| Correctness (mean) | trap | 0.611 (9) | 0.722 (9) | +0.111 |
| Correctness (mean) | multi | 0.643 (7) | 0.929 (7) | +0.286 |
| Correct / partial / wrong | overall | 19 / 5 / 4 | 21 / 5 / 2 | — |
| Correct / partial / wrong | single | 11 / 1 / 0 | 10 / 1 / 1 | — |
| Correct / partial / wrong | trap | 4 / 3 / 2 | 5 / 3 / 1 | — |
| Correct / partial / wrong | multi | 4 / 1 / 2 | 6 / 1 / 0 | — |
| Correct refusals | overall | 0.000 (0/7) | 1.000 (7/7) | +1.000 |
| Correct refusals | unanswerable | 0.000 (0/7) | 1.000 (7/7) | +1.000 |
| Refused / hedged / answered (unanswerable) | overall | 0 / 6 / 1 | 7 / 0 / 0 | — |
| Refused / hedged / answered (unanswerable) | unanswerable | 0 / 6 / 1 | 7 / 0 / 0 | — |
| False refusals | overall | 0.000 (0/28) | 0.036 (1/28) | +0.036 |
| False refusals | single | 0.000 (0/12) | 0.083 (1/12) | +0.083 |
| False refusals | trap | 0.000 (0/9) | 0.000 (0/9) | +0.000 |
| False refusals | multi | 0.000 (0/7) | 0.000 (0/7) | +0.000 |
| Wrong-region answers | overall | 0.222 (2/9) | 0.111 (1/9) | -0.111 |
| Wrong-region answers | trap | 0.222 (2/9) | 0.111 (1/9) | -0.111 |
| Other-region sources (mean) | overall | 1.889 (9) | 0.000 (9) | -1.889 |
| Other-region sources (mean) | trap | 1.889 (9) | 0.000 (9) | -1.889 |
| Faithfulness (mean) | overall | 0.660 (28) | 0.836 (28) | +0.176 |
| Faithfulness (mean) | single | 0.622 (12) | 0.830 (12) | +0.208 |
| Faithfulness (mean) | trap | 0.653 (9) | 0.906 (9) | +0.253 |
| Faithfulness (mean) | multi | 0.734 (7) | 0.756 (7) | +0.022 |
| No faithfulness value | overall | 0 | 0 | — |
| No faithfulness value | single | 0 | 0 | — |
| No faithfulness value | trap | 0 | 0 | — |
| No faithfulness value | multi | 0 | 0 | — |
| Answers with a citation | overall | 0.000 (0/28) | 0.964 (27/28) | +0.964 |
| Answers with a citation | single | 0.000 (0/12) | 0.917 (11/12) | +0.917 |
| Answers with a citation | trap | 0.000 (0/9) | 1.000 (9/9) | +1.000 |
| Answers with a citation | multi | 0.000 (0/7) | 1.000 (7/7) | +1.000 |
| Supported citations | overall | none judged | 0.856 (154/180) | — |
| Supported citations | single | none judged | 0.978 (44/45) | — |
| Supported citations | trap | none judged | 0.805 (66/82) | — |
| Supported citations | multi | none judged | 0.830 (44/53) | — |
| Cost per question (mean, USD) | overall | $0.000889 | $0.000732 | -0.000157 |
| Cost per question (mean, USD) | single | $0.000709 | $0.000664 | -0.000045 |
| Cost per question (mean, USD) | trap | $0.001046 | $0.001035 | -0.000011 |
| Cost per question (mean, USD) | multi | $0.000949 | $0.000892 | -0.000057 |
| Cost per question (mean, USD) | unanswerable | $0.000936 | $0.000300 | -0.000636 |
| Latency p50 (ms) | overall | 5178 | 5037 | -141 |
| Latency p50 (ms) | single | 3112 | 4295 | +1183 |
| Latency p50 (ms) | trap | 5178 | 6399 | +1221 |
| Latency p50 (ms) | multi | 5276 | 5897 | +621 |
| Latency p50 (ms) | unanswerable | 6947 | 1257 | -5690 |
| Latency p95 (ms) | overall | 8278 | 8492 | +214 |
| Latency p95 (ms) | single | 6088 | 6135 | +47 |
| Latency p95 (ms) | trap | 8420 | 9895 | +1475 |
| Latency p95 (ms) | multi | 8287 | 7705 | -582 |
| Latency p95 (ms) | unanswerable | 7766 | 1748 | -6018 |
