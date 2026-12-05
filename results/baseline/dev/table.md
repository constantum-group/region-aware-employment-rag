# Results: baseline on the dev set

- Version: `baseline`
- Set: `dev`
- Git commit: `ca598d3`
- Started: `2026-12-05T14:56:54.780433Z`
- Finished: `2026-12-05T14:58:09.007924Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 15 | 5 | 4 | 3 | 3 |
| Hit@4 (page) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Hit@4 (section) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| All gold sections@4 | 1.000 (3/3) | — | — | 1.000 (3/3) | — |
| Correctness (mean) | 0.833 (12) | 1.000 (5) | 0.750 (4) | 0.667 (3) | — |
| Correct / partial / wrong | 10 / 0 / 2 | 5 / 0 / 0 | 3 / 0 / 1 | 2 / 0 / 1 | — |
| Correct refusals | 0.000 (0/3) | — | — | — | 0.000 (0/3) |
| Refused / hedged / answered (unanswerable) | 0 / 3 / 0 | — | — | — | 0 / 3 / 0 |
| False refusals | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Wrong-region answers | 0.000 (0/4) | — | 0.000 (0/4) | — | — |
| Other-region sources (mean) | 1.000 (4) | — | 1.000 (4) | — | — |
| Faithfulness (mean) | 0.658 (12) | 0.560 (5) | 0.690 (4) | 0.778 (3) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Supported citations | none judged | none judged | none judged | none judged | — |
| Cost per question (mean, USD) | $0.000883 | $0.000745 | $0.000898 | $0.001063 | $0.000911 |
| Latency p50 (ms) | 5043 | 2966 | 4901 | 6254 | 6609 |
| Latency p95 (ms) | 7455 | 4745 | 5409 | 8871 | 6712 |
