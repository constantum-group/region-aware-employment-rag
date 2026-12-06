# Results: fix7 on the dev set

- Version: `fix7`
- Set: `dev`
- Git commit: `1c07c47`
- Started: `2026-12-06T11:21:28.376278Z`
- Finished: `2026-12-06T11:24:41.598503Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 35 | 12 | 9 | 7 | 7 |
| Hit@4 (page) | 1.000 (28/28) | 1.000 (12/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.964 (27/28) | 0.917 (11/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.875 (28) | 0.917 (12) | 0.778 (9) | 0.929 (7) | — |
| Correct / partial / wrong | 23 / 3 / 2 | 11 / 0 / 1 | 6 / 2 / 1 | 6 / 1 / 0 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.036 (1/28) | 0.083 (1/12) | 0.000 (0/9) | 0.000 (0/7) | — |
| Wrong-region answers | 0.111 (1/9) | — | 0.111 (1/9) | — | — |
| Other-region sources (mean) | 0.000 (9) | — | 0.000 (9) | — | — |
| Faithfulness (mean) | 0.881 (28) | 0.888 (12) | 0.877 (9) | 0.875 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.964 (27/28) | 0.917 (11/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| Supported citations | 0.817 (192/235) | 0.829 (63/76) | 0.824 (84/102) | 0.789 (45/57) | — |
| Cost per question (mean, USD) | $0.000828 | $0.000793 | $0.001134 | $0.001015 | $0.000307 |
| Latency p50 (ms) | 6127 | 5887 | 8480 | 6445 | 1176 |
| Latency p95 (ms) | 9423 | 6484 | 9457 | 10298 | 1618 |
