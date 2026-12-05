# Comparison: fix2 and fix3a on the dev set

| | A: fix2 | B: fix3a |
|---|---|---|
| Version | `fix2` | `fix3a` |
| Set | `dev` | `dev` |
| Git commit | `4b11b43` | `4b11b43` |
| Started | `2026-12-05T14:06:51.176063Z` | `2026-12-05T14:13:00.516258Z` |
| Finished | `2026-12-05T14:08:04.345904Z` | `2026-12-05T14:14:07.274282Z` |
| Forced | `false` | `false` |

| Metric | Group | A: fix2 | B: fix3a | Delta |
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
| All gold sections@4 | overall | 0.667 (2/3) | 0.667 (2/3) | +0.000 |
| All gold sections@4 | multi | 0.667 (2/3) | 0.667 (2/3) | +0.000 |
| Correctness (mean) | overall | 0.667 (12) | 0.750 (12) | +0.083 |
| Correctness (mean) | single | 0.800 (5) | 1.000 (5) | +0.200 |
| Correctness (mean) | trap | 0.625 (4) | 0.500 (4) | -0.125 |
| Correctness (mean) | multi | 0.500 (3) | 0.667 (3) | +0.167 |
| Correct / partial / wrong | overall | 7 / 2 / 3 | 7 / 4 / 1 | — |
| Correct / partial / wrong | single | 4 / 0 / 1 | 5 / 0 / 0 | — |
| Correct / partial / wrong | trap | 2 / 1 / 1 | 1 / 2 / 1 | — |
| Correct / partial / wrong | multi | 1 / 1 / 1 | 1 / 2 / 0 | — |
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
| Other-region sources (mean) | overall | 0.000 (4) | 0.000 (4) | +0.000 |
| Other-region sources (mean) | trap | 0.000 (4) | 0.000 (4) | +0.000 |
| Faithfulness (mean) | overall | 0.554 (12) | 0.568 (12) | +0.014 |
| Faithfulness (mean) | single | 0.568 (5) | 0.628 (5) | +0.060 |
| Faithfulness (mean) | trap | 0.485 (4) | 0.426 (4) | -0.058 |
| Faithfulness (mean) | multi | 0.622 (3) | 0.656 (3) | +0.034 |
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
| Cost per question (mean, USD) | overall | $0.000521 | $0.000486 | -0.000035 |
| Cost per question (mean, USD) | single | $0.000403 | $0.000390 | -0.000013 |
| Cost per question (mean, USD) | trap | $0.000530 | $0.000456 | -0.000074 |
| Cost per question (mean, USD) | multi | $0.000716 | $0.000566 | -0.000151 |
| Cost per question (mean, USD) | unanswerable | $0.000512 | $0.000607 | +0.000094 |
| Latency p50 (ms) | overall | 4740 | 3580 | -1160 |
| Latency p50 (ms) | single | 3634 | 3310 | -324 |
| Latency p50 (ms) | trap | 4725 | 3524 | -1201 |
| Latency p50 (ms) | multi | 8315 | 4387 | -3928 |
| Latency p50 (ms) | unanswerable | 5366 | 6070 | +704 |
| Latency p95 (ms) | overall | 8374 | 7653 | -721 |
| Latency p95 (ms) | single | 4720 | 4178 | -542 |
| Latency p95 (ms) | trap | 5089 | 4464 | -625 |
| Latency p95 (ms) | multi | 8492 | 7884 | -608 |
| Latency p95 (ms) | unanswerable | 5563 | 7256 | +1693 |
