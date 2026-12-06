# Results: baseline on the dev set

- Version: `baseline`
- Set: `dev`
- Git commit: `15e38c7`
- Started: `2026-12-06T09:31:19.616882Z`
- Finished: `2026-12-06T09:34:35.590202Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 35 | 12 | 9 | 7 | 7 |
| Hit@4 (page) | 0.964 (27/28) | 1.000 (12/12) | 0.889 (8/9) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.929 (26/28) | 0.917 (11/12) | 0.889 (8/9) | 1.000 (7/7) | — |
| All gold sections@4 | 0.857 (6/7) | — | — | 0.857 (6/7) | — |
| Correctness (mean) | 0.786 (28) | 0.958 (12) | 0.611 (9) | 0.714 (7) | — |
| Correct / partial / wrong | 21 / 2 / 5 | 11 / 1 / 0 | 5 / 1 / 3 | 5 / 0 / 2 | — |
| Correct refusals | 0.000 (0/7) | — | — | — | 0.000 (0/7) |
| Refused / hedged / answered (unanswerable) | 0 / 6 / 1 | — | — | — | 0 / 6 / 1 |
| False refusals | 0.000 (0/28) | 0.000 (0/12) | 0.000 (0/9) | 0.000 (0/7) | — |
| Wrong-region answers | 0.444 (4/9) | — | 0.444 (4/9) | — | — |
| Other-region sources (mean) | 1.889 (9) | — | 1.889 (9) | — | — |
| Faithfulness (mean) | 0.682 (28) | 0.663 (12) | 0.619 (9) | 0.795 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.000 (0/28) | 0.000 (0/12) | 0.000 (0/9) | 0.000 (0/7) | — |
| Supported citations | none judged | none judged | none judged | none judged | — |
| Cost per question (mean, USD) | $0.000914 | $0.000726 | $0.001073 | $0.001024 | $0.000920 |
| Latency p50 (ms) | 5627 | 3499 | 6943 | 6085 | 6246 |
| Latency p95 (ms) | 8871 | 6410 | 7987 | 10768 | 9204 |
