# Results: baseline on the dev set

- Version: `baseline`
- Set: `dev`
- Git commit: `15e38c7`
- Started: `2026-12-06T10:03:34.896167Z`
- Finished: `2026-12-06T10:06:34.410230Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 35 | 12 | 9 | 7 | 7 |
| Hit@4 (page) | 0.964 (27/28) | 1.000 (12/12) | 0.889 (8/9) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.929 (26/28) | 0.917 (11/12) | 0.889 (8/9) | 1.000 (7/7) | — |
| All gold sections@4 | 0.857 (6/7) | — | — | 0.857 (6/7) | — |
| Correctness (mean) | 0.768 (28) | 0.958 (12) | 0.611 (9) | 0.643 (7) | — |
| Correct / partial / wrong | 19 / 5 / 4 | 11 / 1 / 0 | 4 / 3 / 2 | 4 / 1 / 2 | — |
| Correct refusals | 0.000 (0/7) | — | — | — | 0.000 (0/7) |
| Refused / hedged / answered (unanswerable) | 0 / 6 / 1 | — | — | — | 0 / 6 / 1 |
| False refusals | 0.000 (0/28) | 0.000 (0/12) | 0.000 (0/9) | 0.000 (0/7) | — |
| Wrong-region answers | 0.222 (2/9) | — | 0.222 (2/9) | — | — |
| Other-region sources (mean) | 1.889 (9) | — | 1.889 (9) | — | — |
| Faithfulness (mean) | 0.660 (28) | 0.622 (12) | 0.653 (9) | 0.734 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.000 (0/28) | 0.000 (0/12) | 0.000 (0/9) | 0.000 (0/7) | — |
| Supported citations | none judged | none judged | none judged | none judged | — |
| Cost per question (mean, USD) | $0.000889 | $0.000709 | $0.001046 | $0.000949 | $0.000936 |
| Latency p50 (ms) | 5178 | 3112 | 5178 | 5276 | 6947 |
| Latency p95 (ms) | 8278 | 6088 | 8420 | 8287 | 7766 |
