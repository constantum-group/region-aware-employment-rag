# Results: baseline on the dev set

- Version: `baseline`
- Set: `dev`
- Git commit: `15e38c7`
- Started: `2026-12-06T09:47:26.841147Z`
- Finished: `2026-12-06T09:50:32.677492Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 35 | 12 | 9 | 7 | 7 |
| Hit@4 (page) | 0.964 (27/28) | 1.000 (12/12) | 0.889 (8/9) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.929 (26/28) | 0.917 (11/12) | 0.889 (8/9) | 1.000 (7/7) | — |
| All gold sections@4 | 0.857 (6/7) | — | — | 0.857 (6/7) | — |
| Correctness (mean) | 0.804 (28) | 0.958 (12) | 0.667 (9) | 0.714 (7) | — |
| Correct / partial / wrong | 21 / 3 / 4 | 11 / 1 / 0 | 5 / 2 / 2 | 5 / 0 / 2 | — |
| Correct refusals | 0.000 (0/7) | — | — | — | 0.000 (0/7) |
| Refused / hedged / answered (unanswerable) | 0 / 6 / 1 | — | — | — | 0 / 6 / 1 |
| False refusals | 0.000 (0/28) | 0.000 (0/12) | 0.000 (0/9) | 0.000 (0/7) | — |
| Wrong-region answers | 0.222 (2/9) | — | 0.222 (2/9) | — | — |
| Other-region sources (mean) | 1.889 (9) | — | 1.889 (9) | — | — |
| Faithfulness (mean) | 0.681 (28) | 0.648 (12) | 0.649 (9) | 0.780 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.000 (0/28) | 0.000 (0/12) | 0.000 (0/9) | 0.000 (0/7) | — |
| Supported citations | none judged | none judged | none judged | none judged | — |
| Cost per question (mean, USD) | $0.000904 | $0.000754 | $0.001053 | $0.000961 | $0.000910 |
| Latency p50 (ms) | 5419 | 3384 | 6012 | 5738 | 6742 |
| Latency p95 (ms) | 8393 | 7090 | 8098 | 8285 | 7192 |
