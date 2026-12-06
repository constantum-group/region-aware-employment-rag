# Results: fix5-top8 on the dev set

- Version: `fix5-top8`
- Set: `dev`
- Git commit: `15e38c7`
- Started: `2026-12-06T10:33:38.007894Z`
- Finished: `2026-12-06T10:36:30.991242Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 35 | 12 | 9 | 7 | 7 |
| Hit@4 (page) | 1.000 (28/28) | 1.000 (12/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.964 (27/28) | 0.917 (11/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.875 (28) | 0.917 (12) | 0.833 (9) | 0.857 (7) | — |
| Correct / partial / wrong | 22 / 5 / 1 | 11 / 0 / 1 | 6 / 3 / 0 | 5 / 2 / 0 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.036 (1/28) | 0.083 (1/12) | 0.000 (0/9) | 0.000 (0/7) | — |
| Wrong-region answers | 0.000 (0/9) | — | 0.000 (0/9) | — | — |
| Other-region sources (mean) | 0.000 (9) | — | 0.000 (9) | — | — |
| Faithfulness (mean) | 0.846 (28) | 0.863 (12) | 0.855 (9) | 0.807 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.964 (27/28) | 0.917 (11/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| Supported citations | 0.780 (142/182) | 0.836 (46/55) | 0.692 (54/78) | 0.857 (42/49) | — |
| Cost per question (mean, USD) | $0.000742 | $0.000688 | $0.001042 | $0.000895 | $0.000296 |
| Latency p50 (ms) | 4837 | 4416 | 7774 | 6235 | 1213 |
| Latency p95 (ms) | 8761 | 6211 | 9779 | 8571 | 1583 |
