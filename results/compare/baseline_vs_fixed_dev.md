# Comparison: baseline and fixed on the dev set

| | A: baseline | B: fixed |
|---|---|---|
| Version | `baseline` | `fixed` |
| Set | `dev` | `dev` |
| Git commit | `d8ba386` | `086a22e` |
| Started | `2026-12-07T13:58:02.832763Z` | `2026-12-07T09:07:18.937088Z` |
| Finished | `2026-12-07T14:00:53.541095Z` | `2026-12-07T09:10:34.677452Z` |
| Forced | `true` | `true` |

| Metric | Group | A: baseline | B: fixed | Delta |
|---|---|---:|---:|---:|
| Questions | overall | 34 | 34 | — |
| Questions | single | 12 | 12 | — |
| Questions | trap | 8 | 8 | — |
| Questions | multi | 7 | 7 | — |
| Questions | unanswerable | 7 | 7 | — |
| Hit@4 (page) | overall | 0.963 (26/27) | 1.000 (27/27) | +0.037 |
| Hit@4 (page) | single | 1.000 (12/12) | 1.000 (12/12) | +0.000 |
| Hit@4 (page) | trap | 0.875 (7/8) | 1.000 (8/8) | +0.125 |
| Hit@4 (page) | multi | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| Hit@4 (section) | overall | 0.926 (25/27) | 0.963 (26/27) | +0.037 |
| Hit@4 (section) | single | 0.917 (11/12) | 0.917 (11/12) | +0.000 |
| Hit@4 (section) | trap | 0.875 (7/8) | 1.000 (8/8) | +0.125 |
| Hit@4 (section) | multi | 1.000 (7/7) | 1.000 (7/7) | +0.000 |
| All gold sections@4 | overall | 0.857 (6/7) | 1.000 (7/7) | +0.143 |
| All gold sections@4 | multi | 0.857 (6/7) | 1.000 (7/7) | +0.143 |
| Correctness (mean) | overall | 0.778 (27) | 0.907 (27) | +0.130 |
| Correctness (mean) | single | 0.958 (12) | 0.917 (12) | -0.042 |
| Correctness (mean) | trap | 0.500 (8) | 0.875 (8) | +0.375 |
| Correctness (mean) | multi | 0.786 (7) | 0.929 (7) | +0.143 |
| Correct / partial / wrong | overall | 19 / 4 / 4 | 23 / 3 / 1 | — |
| Correct / partial / wrong | single | 11 / 1 / 0 | 11 / 0 / 1 | — |
| Correct / partial / wrong | trap | 3 / 2 / 3 | 6 / 2 / 0 | — |
| Correct / partial / wrong | multi | 5 / 1 / 1 | 6 / 1 / 0 | — |
| Correct refusals | overall | 0.000 (0/7) | 1.000 (7/7) | +1.000 |
| Correct refusals | unanswerable | 0.000 (0/7) | 1.000 (7/7) | +1.000 |
| Refused / hedged / answered (unanswerable) | overall | 0 / 6 / 1 | 7 / 0 / 0 | — |
| Refused / hedged / answered (unanswerable) | unanswerable | 0 / 6 / 1 | 7 / 0 / 0 | — |
| False refusals | overall | 0.000 (0/27) | 0.037 (1/27) | +0.037 |
| False refusals | single | 0.000 (0/12) | 0.083 (1/12) | +0.083 |
| False refusals | trap | 0.000 (0/8) | 0.000 (0/8) | +0.000 |
| False refusals | multi | 0.000 (0/7) | 0.000 (0/7) | +0.000 |
| Wrong-region answers | overall | 0.000 (0/8) | 0.000 (0/8) | +0.000 |
| Wrong-region answers | trap | 0.000 (0/8) | 0.000 (0/8) | +0.000 |
| Other-region sources (mean) | overall | 1.750 (8) | 0.000 (8) | -1.750 |
| Other-region sources (mean) | trap | 1.750 (8) | 0.000 (8) | -1.750 |
| Faithfulness (mean) | overall | 0.670 (27) | 0.869 (27) | +0.200 |
| Faithfulness (mean) | single | 0.639 (12) | 0.816 (12) | +0.177 |
| Faithfulness (mean) | trap | 0.603 (8) | 0.918 (8) | +0.315 |
| Faithfulness (mean) | multi | 0.799 (7) | 0.904 (7) | +0.105 |
| No faithfulness value | overall | 0 | 0 | — |
| No faithfulness value | single | 0 | 0 | — |
| No faithfulness value | trap | 0 | 0 | — |
| No faithfulness value | multi | 0 | 0 | — |
| Answers with a citation | overall | 0.000 (0/27) | 0.963 (26/27) | +0.963 |
| Answers with a citation | single | 0.000 (0/12) | 0.917 (11/12) | +0.917 |
| Answers with a citation | trap | 0.000 (0/8) | 1.000 (8/8) | +1.000 |
| Answers with a citation | multi | 0.000 (0/7) | 1.000 (7/7) | +1.000 |
| Supported citations | overall | none judged | 0.829 (179/216) | — |
| Supported citations | single | none judged | 0.895 (68/76) | — |
| Supported citations | trap | none judged | 0.738 (62/84) | — |
| Supported citations | multi | none judged | 0.875 (49/56) | — |
| Cost per question (mean, USD) | overall | $0.000864 | $0.000817 | -0.000047 |
| Cost per question (mean, USD) | single | $0.000736 | $0.000792 | +0.000056 |
| Cost per question (mean, USD) | trap | $0.000988 | $0.001123 | +0.000135 |
| Cost per question (mean, USD) | multi | $0.000871 | $0.001018 | +0.000147 |
| Cost per question (mean, USD) | unanswerable | $0.000932 | $0.000308 | -0.000625 |
| Latency p50 (ms) | overall | 4658 | 6424 | +1766 |
| Latency p50 (ms) | single | 3467 | 6320 | +2853 |
| Latency p50 (ms) | trap | 4679 | 7838 | +3159 |
| Latency p50 (ms) | multi | 4793 | 7047 | +2254 |
| Latency p50 (ms) | unanswerable | 7393 | 1656 | -5737 |
| Latency p95 (ms) | overall | 8326 | 9204 | +878 |
| Latency p95 (ms) | single | 5917 | 6919 | +1002 |
| Latency p95 (ms) | trap | 7754 | 9440 | +1686 |
| Latency p95 (ms) | multi | 6908 | 10614 | +3706 |
| Latency p95 (ms) | unanswerable | 8872 | 1754 | -7118 |
| First words p50 (ms) | overall | 2614 | not measured | — |
| First words p50 (ms) | single | 2046 | not measured | — |
| First words p50 (ms) | trap | 3026 | not measured | — |
| First words p50 (ms) | multi | 2865 | not measured | — |
| First words p50 (ms) | unanswerable | 3924 | not measured | — |
| First words p95 (ms) | overall | 4894 | not measured | — |
| First words p95 (ms) | single | 3812 | not measured | — |
| First words p95 (ms) | trap | 4369 | not measured | — |
| First words p95 (ms) | multi | 4070 | not measured | — |
| First words p95 (ms) | unanswerable | 5217 | not measured | — |
