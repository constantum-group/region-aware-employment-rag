# Comparison: fix1 and fix2 on the dev set

| | A: fix1 | B: fix2 |
|---|---|---|
| Version | `fix1` | `fix2` |
| Set | `dev` | `dev` |
| Git commit | `4b11b43` | `4b11b43` |
| Started | `2026-12-05T14:01:02.838646Z` | `2026-12-05T14:06:51.176063Z` |
| Finished | `2026-12-05T14:02:06.766427Z` | `2026-12-05T14:08:04.345904Z` |
| Forced | `false` | `false` |

| Metric | Group | A: fix1 | B: fix2 | Delta |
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
| Hit@4 (section) | overall | 0.917 (11/12) | 0.917 (11/12) | +0.000 |
| Hit@4 (section) | single | 1.000 (5/5) | 1.000 (5/5) | +0.000 |
| Hit@4 (section) | trap | 0.750 (3/4) | 0.750 (3/4) | +0.000 |
| Hit@4 (section) | multi | 1.000 (3/3) | 1.000 (3/3) | +0.000 |
| All gold sections@4 | overall | 0.000 (0/3) | 0.667 (2/3) | +0.667 |
| All gold sections@4 | multi | 0.000 (0/3) | 0.667 (2/3) | +0.667 |
| Correctness (mean) | overall | 0.708 (12) | 0.667 (12) | -0.042 |
| Correctness (mean) | single | 1.000 (5) | 0.800 (5) | -0.200 |
| Correctness (mean) | trap | 0.375 (4) | 0.625 (4) | +0.250 |
| Correctness (mean) | multi | 0.667 (3) | 0.500 (3) | -0.167 |
| Correct / partial / wrong | overall | 8 / 1 / 3 | 7 / 2 / 3 | — |
| Correct / partial / wrong | single | 5 / 0 / 0 | 4 / 0 / 1 | — |
| Correct / partial / wrong | trap | 1 / 1 / 2 | 2 / 1 / 1 | — |
| Correct / partial / wrong | multi | 2 / 0 / 1 | 1 / 1 / 1 | — |
| Correct refusals | overall | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Correct refusals | unanswerable | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Refused / hedged / answered (unanswerable) | overall | 0 / 2 / 1 | 0 / 2 / 1 | — |
| Refused / hedged / answered (unanswerable) | unanswerable | 0 / 2 / 1 | 0 / 2 / 1 | — |
| False refusals | overall | 0.000 (0/12) | 0.000 (0/12) | +0.000 |
| False refusals | single | 0.000 (0/5) | 0.000 (0/5) | +0.000 |
| False refusals | trap | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| False refusals | multi | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Wrong-region answers | overall | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| Wrong-region answers | trap | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| Other-region sources (mean) | overall | 1.000 (4) | 0.000 (4) | -1.000 |
| Other-region sources (mean) | trap | 1.000 (4) | 0.000 (4) | -1.000 |
| Faithfulness (mean) | overall | 0.531 (12) | 0.554 (12) | +0.023 |
| Faithfulness (mean) | single | 0.477 (5) | 0.568 (5) | +0.091 |
| Faithfulness (mean) | trap | 0.530 (4) | 0.485 (4) | -0.045 |
| Faithfulness (mean) | multi | 0.622 (3) | 0.622 (3) | +0.000 |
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
| Cost per question (mean, USD) | overall | $0.000484 | $0.000521 | +0.000037 |
| Cost per question (mean, USD) | single | $0.000327 | $0.000403 | +0.000076 |
| Cost per question (mean, USD) | trap | $0.000502 | $0.000530 | +0.000028 |
| Cost per question (mean, USD) | multi | $0.000618 | $0.000716 | +0.000098 |
| Cost per question (mean, USD) | unanswerable | $0.000590 | $0.000512 | -0.000078 |
| Latency p50 (ms) | overall | 3962 | 4740 | +778 |
| Latency p50 (ms) | single | 3402 | 3634 | +232 |
| Latency p50 (ms) | trap | 3898 | 4725 | +827 |
| Latency p50 (ms) | multi | 5364 | 8315 | +2951 |
| Latency p50 (ms) | unanswerable | 5999 | 5366 | -633 |
| Latency p95 (ms) | overall | 6427 | 8374 | +1947 |
| Latency p95 (ms) | single | 3500 | 4720 | +1220 |
| Latency p95 (ms) | trap | 4359 | 5089 | +730 |
| Latency p95 (ms) | multi | 7141 | 8492 | +1351 |
| Latency p95 (ms) | unanswerable | 6033 | 5563 | -470 |
