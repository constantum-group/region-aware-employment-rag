# Results: fixed on the test set

- Version: `fixed`
- Set: `test`
- Git commit: `1c6ed61`
- Started: `2026-12-06T11:52:51.428218Z`
- Finished: `2026-12-06T11:56:20.610548Z`
- Forced: `false`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 40 | 15 | 10 | 8 | 7 |
| Hit@4 (page) | 1.000 (33/33) | 1.000 (15/15) | 1.000 (10/10) | 1.000 (8/8) | — |
| Hit@4 (section) | 0.939 (31/33) | 0.867 (13/15) | 1.000 (10/10) | 1.000 (8/8) | — |
| All gold sections@4 | 0.875 (7/8) | — | — | 0.875 (7/8) | — |
| Correctness (mean) | 0.833 (33) | 0.833 (15) | 0.850 (10) | 0.812 (8) | — |
| Correct / partial / wrong | 25 / 5 / 3 | 12 / 1 / 2 | 8 / 1 / 1 | 5 / 3 / 0 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.061 (2/33) | 0.067 (1/15) | 0.100 (1/10) | 0.000 (0/8) | — |
| Wrong-region answers | 0.000 (0/10) | — | 0.000 (0/10) | — | — |
| Other-region sources (mean) | 0.000 (10) | — | 0.000 (10) | — | — |
| Faithfulness (mean) | 0.799 (33) | 0.809 (15) | 0.804 (10) | 0.775 (8) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.970 (32/33) | 0.933 (14/15) | 1.000 (10/10) | 1.000 (8/8) | — |
| Supported citations | 0.798 (182/228) | 0.857 (54/63) | 0.844 (65/77) | 0.716 (63/88) | — |
| Cost per question (mean, USD) | $0.000808 | $0.000736 | $0.000951 | $0.001165 | $0.000352 |
| Latency p50 (ms) | 5258 | 4702 | 6142 | 8499 | 1328 |
| Latency p95 (ms) | 9489 | 6748 | 9046 | 10107 | 2168 |
