# Results: baseline on the test-v2 set

- Version: `baseline`
- Set: `test-v2`
- Git commit: `17e39d3`
- Started: `2026-12-08T20:14:11.207870Z`
- Finished: `2026-12-08T20:18:09.935496Z`
- Forced: `false`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 40 | 15 | 10 | 8 | 7 |
| Hit@4 (page) | 1.000 (33/33) | 1.000 (15/15) | 1.000 (10/10) | 1.000 (8/8) | — |
| Hit@4 (section) | 0.970 (32/33) | 1.000 (15/15) | 1.000 (10/10) | 0.875 (7/8) | — |
| All gold sections@4 | 0.875 (7/8) | — | — | 0.875 (7/8) | — |
| Correctness (mean) | 0.712 (33) | 0.900 (15) | 0.400 (10) | 0.750 (8) | — |
| Correct / partial / wrong | 22 / 3 / 8 | 13 / 1 / 1 | 3 / 2 / 5 | 6 / 0 / 2 | — |
| Correct refusals | 0.000 (0/7) | — | — | — | 0.000 (0/7) |
| Refused / hedged / answered (unanswerable) | 0 / 7 / 0 | — | — | — | 0 / 7 / 0 |
| False refusals | 0.000 (0/33) | 0.000 (0/15) | 0.000 (0/10) | 0.000 (0/8) | — |
| Wrong-region answers | 0.400 (4/10) | — | 0.400 (4/10) | — | — |
| Other-region sources (mean) | 2.000 (10) | — | 2.000 (10) | — | — |
| Faithfulness (mean) | 0.700 (33) | 0.769 (15) | 0.609 (10) | 0.684 (8) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.000 (0/33) | 0.000 (0/15) | 0.000 (0/10) | 0.000 (0/8) | — |
| Supported citations | none judged | none judged | none judged | none judged | — |
| Cost per question (mean, USD) | $0.000909 | $0.000729 | $0.001163 | $0.001009 | $0.000816 |
| Latency p50 (ms) | 5750 | 3703 | 7441 | 6310 | 6303 |
| Latency p95 (ms) | 10052 | 6790 | 11040 | 9476 | 8292 |
| First words p50 (ms) | 4142 | 2693 | 5050 | 4476 | 4096 |
| First words p95 (ms) | 7080 | 4485 | 8348 | 6333 | 5121 |
