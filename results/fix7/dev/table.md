# Results: fix7 on the dev set

- Version: `fix7`
- Set: `dev`
- Git commit: `1c07c47`
- Started: `2026-12-06T11:36:47.741270Z`
- Finished: `2026-12-06T11:39:54.364430Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 35 | 12 | 9 | 7 | 7 |
| Hit@4 (page) | 1.000 (28/28) | 1.000 (12/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.964 (27/28) | 0.917 (11/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.821 (28) | 0.792 (12) | 0.833 (9) | 0.857 (7) | — |
| Correct / partial / wrong | 22 / 2 / 4 | 9 / 1 / 2 | 7 / 1 / 1 | 6 / 0 / 1 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.036 (1/28) | 0.083 (1/12) | 0.000 (0/9) | 0.000 (0/7) | — |
| Wrong-region answers | 0.000 (0/9) | — | 0.000 (0/9) | — | — |
| Other-region sources (mean) | 0.000 (9) | — | 0.000 (9) | — | — |
| Faithfulness (mean) | 0.841 (28) | 0.816 (12) | 0.906 (9) | 0.802 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.964 (27/28) | 0.917 (11/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| Supported citations | 0.819 (185/226) | 0.870 (60/69) | 0.748 (77/103) | 0.889 (48/54) | — |
| Cost per question (mean, USD) | $0.000802 | $0.000768 | $0.001132 | $0.000922 | $0.000314 |
| Latency p50 (ms) | 5793 | 5484 | 7736 | 6115 | 1372 |
| Latency p95 (ms) | 8473 | 7223 | 10315 | 7374 | 1518 |
