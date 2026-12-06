# Comparison: fix3a and fix5 on the dev set

| | A: fix3a | B: fix5 |
|---|---|---|
| Version | `fix3a` | `fix5` |
| Set | `dev` | `dev` |
| Git commit | `4b11b43` | `e45810b` |
| Started | `2026-12-05T14:13:00.516258Z` | `2026-12-05T16:28:31.601149Z` |
| Finished | `2026-12-05T14:14:07.274282Z` | `2026-12-05T16:34:14.643581Z` |
| Forced | `false` | `true` |

| Metric | Group | A: fix3a | B: fix5 | Delta |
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
| Correctness (mean) | overall | 0.750 (12) | 0.750 (12) | +0.000 |
| Correctness (mean) | single | 1.000 (5) | 1.000 (5) | +0.000 |
| Correctness (mean) | trap | 0.500 (4) | 0.500 (4) | +0.000 |
| Correctness (mean) | multi | 0.667 (3) | 0.667 (3) | +0.000 |
| Correct / partial / wrong | overall | 7 / 4 / 1 | 9 / 0 / 3 | — |
| Correct / partial / wrong | single | 5 / 0 / 0 | 5 / 0 / 0 | — |
| Correct / partial / wrong | trap | 1 / 2 / 1 | 2 / 0 / 2 | — |
| Correct / partial / wrong | multi | 1 / 2 / 0 | 2 / 0 / 1 | — |
| Correct refusals | overall | 0.000 (0/3) | 1.000 (3/3) | +1.000 |
| Correct refusals | unanswerable | 0.000 (0/3) | 1.000 (3/3) | +1.000 |
| Refused / hedged / answered (unanswerable) | overall | 0 / 2 / 1 | 3 / 0 / 0 | — |
| Refused / hedged / answered (unanswerable) | unanswerable | 0 / 2 / 1 | 3 / 0 / 0 | — |
| False refusals | overall | 0.000 (0/12) | 0.000 (0/12) | +0.000 |
| False refusals | single | 0.000 (0/5) | 0.000 (0/5) | +0.000 |
| False refusals | trap | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| False refusals | multi | 0.000 (0/3) | 0.000 (0/3) | +0.000 |
| Wrong-region answers | overall | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| Wrong-region answers | trap | 0.000 (0/4) | 0.000 (0/4) | +0.000 |
| Other-region sources (mean) | overall | 0.000 (4) | 0.000 (4) | +0.000 |
| Other-region sources (mean) | trap | 0.000 (4) | 0.000 (4) | +0.000 |
| Faithfulness (mean) | overall | 0.568 (12) | 0.847 (12) | +0.279 |
| Faithfulness (mean) | single | 0.628 (5) | 0.813 (5) | +0.184 |
| Faithfulness (mean) | trap | 0.426 (4) | 0.915 (4) | +0.488 |
| Faithfulness (mean) | multi | 0.656 (3) | 0.815 (3) | +0.159 |
| No faithfulness value | overall | 0 | 0 | — |
| No faithfulness value | single | 0 | 0 | — |
| No faithfulness value | trap | 0 | 0 | — |
| No faithfulness value | multi | 0 | 0 | — |
| Answers with a citation | overall | 0.000 (0/12) | 1.000 (12/12) | +1.000 |
| Answers with a citation | single | 0.000 (0/5) | 1.000 (5/5) | +1.000 |
| Answers with a citation | trap | 0.000 (0/4) | 1.000 (4/4) | +1.000 |
| Answers with a citation | multi | 0.000 (0/3) | 1.000 (3/3) | +1.000 |
| Supported citations | overall | none judged | 0.734 (69/94) | — |
| Supported citations | single | none judged | 0.839 (26/31) | — |
| Supported citations | trap | none judged | 0.655 (19/29) | — |
| Supported citations | multi | none judged | 0.706 (24/34) | — |
| Cost per question (mean, USD) | overall | $0.000486 | $0.000696 | +0.000210 |
| Cost per question (mean, USD) | single | $0.000390 | $0.000736 | +0.000346 |
| Cost per question (mean, USD) | trap | $0.000456 | $0.000880 | +0.000424 |
| Cost per question (mean, USD) | multi | $0.000566 | $0.000885 | +0.000320 |
| Cost per question (mean, USD) | unanswerable | $0.000607 | $0.000193 | -0.000413 |
| Latency p50 (ms) | overall | 3580 | 5763 | +2183 |
| Latency p50 (ms) | single | 3310 | 5389 | +2079 |
| Latency p50 (ms) | trap | 3524 | 6304 | +2780 |
| Latency p50 (ms) | multi | 4387 | 6842 | +2455 |
| Latency p50 (ms) | unanswerable | 6070 | 1279 | -4791 |
| Latency p95 (ms) | overall | 7653 | 7968 | +315 |
| Latency p95 (ms) | single | 4178 | 7095 | +2917 |
| Latency p95 (ms) | trap | 4464 | 8403 | +3939 |
| Latency p95 (ms) | multi | 7884 | 7551 | -333 |
| Latency p95 (ms) | unanswerable | 7256 | 1306 | -5950 |
