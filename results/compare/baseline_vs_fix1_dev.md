# Comparison: baseline and fix1 on the dev set

| | A: baseline | B: fix1 |
|---|---|---|
| Version | `baseline` | `fix1` |
| Set | `dev` | `dev` |
| Git commit | `cbefa6f` | `4b11b43` |
| Started | `2026-12-04T14:01:15.580532Z` | `2026-12-05T14:01:02.838646Z` |
| Finished | `2026-12-04T14:02:32.917838Z` | `2026-12-05T14:02:06.766427Z` |
| Forced | `true` | `false` |

| Metric | Group | A: baseline | B: fix1 | Delta |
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
| Hit@4 (section) | overall | 1.000 (12/12) | 0.917 (11/12) | -0.083 |
| Hit@4 (section) | single | 1.000 (5/5) | 1.000 (5/5) | +0.000 |
| Hit@4 (section) | trap | 1.000 (4/4) | 0.750 (3/4) | -0.250 |
| Hit@4 (section) | multi | 1.000 (3/3) | 1.000 (3/3) | +0.000 |
| All gold sections@4 | overall | 1.000 (3/3) | 0.000 (0/3) | -1.000 |
| All gold sections@4 | multi | 1.000 (3/3) | 0.000 (0/3) | -1.000 |
| Correctness (mean) | overall | 0.667 (12) | 0.708 (12) | +0.042 |
| Correctness (mean) | single | 0.900 (5) | 1.000 (5) | +0.100 |
| Correctness (mean) | trap | 0.625 (4) | 0.375 (4) | -0.250 |
| Correctness (mean) | multi | 0.333 (3) | 0.667 (3) | +0.333 |
| Correct / partial / wrong | overall | 7 / 2 / 3 | 8 / 1 / 3 | — |
| Correct / partial / wrong | single | 4 / 1 / 0 | 5 / 0 / 0 | — |
| Correct / partial / wrong | trap | 2 / 1 / 1 | 1 / 1 / 2 | — |
| Correct / partial / wrong | multi | 1 / 0 / 2 | 2 / 0 / 1 | — |
| Correct refusals | overall | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Correct refusals | unanswerable | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Refused / hedged / answered (unanswerable) | overall | 0 / 2 / 1 | 0 / 2 / 1 | — |
| Refused / hedged / answered (unanswerable) | unanswerable | 0 / 2 / 1 | 0 / 2 / 1 | — |
| False refusals | overall | 0.000 (0/12) | 0.000 (0/12) | +0.000 |
| False refusals | single | 0.000 (0/5) | 0.000 (0/5) | +0.000 |
| False refusals | trap | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| False refusals | multi | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Wrong-region answers | overall | 0.250 (1/4) | 0.000 (0/4) | -0.250 |
| Wrong-region answers | trap | 0.250 (1/4) | 0.000 (0/4) | -0.250 |
| Other-region sources (mean) | overall | 1.000 (4) | 1.000 (4) | +0.000 |
| Other-region sources (mean) | trap | 1.000 (4) | 1.000 (4) | +0.000 |
| Faithfulness (mean) | overall | 0.660 (12) | 0.531 (12) | -0.129 |
| Faithfulness (mean) | single | 0.538 (5) | 0.477 (5) | -0.062 |
| Faithfulness (mean) | trap | 0.772 (4) | 0.530 (4) | -0.243 |
| Faithfulness (mean) | multi | 0.711 (3) | 0.622 (3) | -0.089 |
| No faithfulness value | overall | 0 | 0 | — |
| No faithfulness value | single | 0 | 0 | — |
| No faithfulness value | trap | 0 | 0 | — |
| No faithfulness value | multi | 0 | 0 | — |
| Answers with a citation | overall | 0.000 (0/12) | 0.000 (0/12) | +0.000 |
| Answers with a citation | single | 0.000 (0/5) | 0.000 (0/5) | +0.000 |
| Answers with a citation | trap | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| Answers with a citation | multi | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Supported citations | overall | none judged | none judged | — |
| Supported citations | single | none judged | none judged | — |
| Supported citations | trap | none judged | none judged | — |
| Supported citations | multi | none judged | none judged | — |
| Cost per question (mean, USD) | overall | $0.000901 | $0.000484 | -0.000417 |
| Cost per question (mean, USD) | single | $0.000714 | $0.000327 | -0.000387 |
| Cost per question (mean, USD) | trap | $0.000967 | $0.000502 | -0.000465 |
| Cost per question (mean, USD) | multi | $0.001136 | $0.000618 | -0.000518 |
| Cost per question (mean, USD) | unanswerable | $0.000891 | $0.000590 | -0.000301 |
| Latency p50 (ms) | overall | 5011 | 3962 | -1049 |
| Latency p50 (ms) | single | 2811 | 3402 | +591 |
| Latency p50 (ms) | trap | 5230 | 3898 | -1332 |
| Latency p50 (ms) | multi | 6577 | 5364 | -1213 |
| Latency p50 (ms) | unanswerable | 7060 | 5999 | -1061 |
| Latency p95 (ms) | overall | 7927 | 6427 | -1500 |
| Latency p95 (ms) | single | 4400 | 3500 | -900 |
| Latency p95 (ms) | trap | 6729 | 4359 | -2370 |
| Latency p95 (ms) | multi | 9085 | 7141 | -1944 |
| Latency p95 (ms) | unanswerable | 7286 | 6033 | -1253 |
