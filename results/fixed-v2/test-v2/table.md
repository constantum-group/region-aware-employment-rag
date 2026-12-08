# Results: fixed-v2 on the test-v2 set

- Version: `fixed-v2`
- Set: `test-v2`
- Git commit: `17e39d3`
- Started: `2026-12-08T20:56:16.219903Z`
- Finished: `2026-12-08T20:58:03.037162Z`
- Forced: `false`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 40 | 15 | 10 | 8 | 7 |
| Hit@4 (page) | 1.000 (33/33) | 1.000 (15/15) | 1.000 (10/10) | 1.000 (8/8) | — |
| Hit@4 (section) | 1.000 (33/33) | 1.000 (15/15) | 1.000 (10/10) | 1.000 (8/8) | — |
| All gold sections@4 | 0.875 (7/8) | — | — | 0.875 (7/8) | — |
| Correctness (mean) | 0.758 (33) | 0.833 (15) | 0.550 (10) | 0.875 (8) | — |
| Correct / partial / wrong | 23 / 4 / 6 | 12 / 1 / 2 | 4 / 3 / 3 | 7 / 0 / 1 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.000 (0/33) | 0.000 (0/15) | 0.000 (0/10) | 0.000 (0/8) | — |
| Wrong-region answers | 0.000 (0/10) | — | 0.000 (0/10) | — | — |
| Other-region sources (mean) | 0.000 (10) | — | 0.000 (10) | — | — |
| Faithfulness (mean) | 0.784 (33) | 0.807 (15) | 0.677 (10) | 0.875 (8) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 1.000 (33/33) | 1.000 (15/15) | 1.000 (10/10) | 1.000 (8/8) | — |
| Supported citations | 0.853 (180/211) | 0.882 (60/68) | 0.779 (60/77) | 0.909 (60/66) | — |
| Cost per question (mean, USD) | $0.007701 | $0.007523 | $0.008552 | $0.009113 | $0.005250 |
| Latency p50 (ms) | 2620 | 2615 | 3363 | 3191 | 1666 |
| Latency p95 (ms) | 4079 | 3156 | 3929 | 4566 | 1797 |
| First words p50 (ms) | 1516 | 1556 | 1358 | 1438 | 1509 |
| First words p95 (ms) | 1869 | 1873 | 1852 | 1984 | 1728 |
