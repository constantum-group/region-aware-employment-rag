# Comparison: baseline and fix4 on the dev set

| | A: baseline | B: fix4 |
|---|---|---|
| Version | `baseline` | `fix4` |
| Set | `dev` | `dev` |
| Git commit | `cbefa6f` | `af7e8bc` |
| Started | `2026-12-04T14:01:15.580532Z` | `2026-12-05T13:43:34.214459Z` |
| Finished | `2026-12-04T14:02:32.917838Z` | `2026-12-05T13:45:04.042828Z` |
| Forced | `true` | `false` |

| Metric | Group | A: baseline | B: fix4 | Delta |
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
| Hit@4 (section) | overall | 1.000 (12/12) | 1.000 (12/12) | +0.000 |
| Hit@4 (section) | single | 1.000 (5/5) | 1.000 (5/5) | +0.000 |
| Hit@4 (section) | trap | 1.000 (4/4) | 1.000 (4/4) | +0.000 |
| Hit@4 (section) | multi | 1.000 (3/3) | 1.000 (3/3) | +0.000 |
| All gold sections@4 | overall | 1.000 (3/3) | 1.000 (3/3) | +0.000 |
| All gold sections@4 | multi | 1.000 (3/3) | 1.000 (3/3) | +0.000 |
| Correctness (mean) | overall | 0.667 (12) | 0.833 (12) | +0.167 |
| Correctness (mean) | single | 0.900 (5) | 0.900 (5) | +0.000 |
| Correctness (mean) | trap | 0.625 (4) | 0.750 (4) | +0.125 |
| Correctness (mean) | multi | 0.333 (3) | 0.833 (3) | +0.500 |
| Correct / partial / wrong | overall | 7 / 2 / 3 | 8 / 4 / 0 | — |
| Correct / partial / wrong | single | 4 / 1 / 0 | 4 / 1 / 0 | — |
| Correct / partial / wrong | trap | 2 / 1 / 1 | 2 / 2 / 0 | — |
| Correct / partial / wrong | multi | 1 / 0 / 2 | 2 / 1 / 0 | — |
| Correct refusals | overall | 0.000 (0/3) | 1.000 (3/3) | +1.000 |
| Correct refusals | unanswerable | 0.000 (0/3) | 1.000 (3/3) | +1.000 |
| Refused / hedged / answered (unanswerable) | overall | 0 / 2 / 1 | 3 / 0 / 0 | — |
| Refused / hedged / answered (unanswerable) | unanswerable | 0 / 2 / 1 | 3 / 0 / 0 | — |
| False refusals | overall | 0.000 (0/12) | 0.000 (0/12) | +0.000 |
| False refusals | single | 0.000 (0/5) | 0.000 (0/5) | +0.000 |
| False refusals | trap | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| False refusals | multi | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Wrong-region answers | overall | 0.250 (1/4) | 0.000 (0/4) | -0.250 |
| Wrong-region answers | trap | 0.250 (1/4) | 0.000 (0/4) | -0.250 |
| Other-region sources (mean) | overall | 1.000 (4) | 0.000 (4) | -1.000 |
| Other-region sources (mean) | trap | 1.000 (4) | 0.000 (4) | -1.000 |
| Faithfulness (mean) | overall | 0.660 (12) | 0.670 (12) | +0.010 |
| Faithfulness (mean) | single | 0.538 (5) | 0.636 (5) | +0.098 |
| Faithfulness (mean) | trap | 0.772 (4) | 0.648 (4) | -0.125 |
| Faithfulness (mean) | multi | 0.711 (3) | 0.756 (3) | +0.045 |
| No faithfulness value | overall | 0 | 0 | — |
| No faithfulness value | single | 0 | 0 | — |
| No faithfulness value | trap | 0 | 0 | — |
| No faithfulness value | multi | 0 | 0 | — |
| Answers with a citation | overall | 0.000 (0/12) | 1.000 (12/12) | +1.000 |
| Answers with a citation | single | 0.000 (0/5) | 1.000 (5/5) | +1.000 |
| Answers with a citation | trap | 0.000 (0/4) | 1.000 (4/4) | +1.000 |
| Answers with a citation | multi | 0.000 (0/3) | 1.000 (3/3) | +1.000 |
| Supported citations | overall | none judged | 0.571 (28/49) | — |
| Supported citations | single | none judged | 0.667 (12/18) | — |
| Supported citations | trap | none judged | 0.529 (9/17) | — |
| Supported citations | multi | none judged | 0.500 (7/14) | — |
| Cost per question (mean, USD) | overall | $0.000901 | $0.001167 | +0.000265 |
| Cost per question (mean, USD) | single | $0.000714 | $0.001138 | +0.000425 |
| Cost per question (mean, USD) | trap | $0.000967 | $0.001279 | +0.000312 |
| Cost per question (mean, USD) | multi | $0.001136 | $0.001214 | +0.000078 |
| Cost per question (mean, USD) | unanswerable | $0.000891 | $0.001017 | +0.000126 |
| Latency p50 (ms) | overall | 5011 | 6254 | +1243 |
| Latency p50 (ms) | single | 2811 | 6316 | +3505 |
| Latency p50 (ms) | trap | 5230 | 6040 | +810 |
| Latency p50 (ms) | multi | 6577 | 6635 | +58 |
| Latency p50 (ms) | unanswerable | 7060 | 4911 | -2149 |
| Latency p95 (ms) | overall | 7927 | 8037 | +110 |
| Latency p95 (ms) | single | 4400 | 7617 | +3217 |
| Latency p95 (ms) | trap | 6729 | 7361 | +632 |
| Latency p95 (ms) | multi | 9085 | 8413 | -672 |
| Latency p95 (ms) | unanswerable | 7286 | 5451 | -1835 |
