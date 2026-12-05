# Results: baseline on the test set

- Version: `baseline`
- Set: `test`
- Git commit: `325e8fe`
- Started: `2026-12-05T15:12:31.508939Z`
- Finished: `2026-12-05T15:15:45.351949Z`
- Forced: `false`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 40 | 15 | 10 | 8 | 7 |
| Hit@4 (page) | 0.970 (32/33) | 1.000 (15/15) | 1.000 (10/10) | 0.875 (7/8) | — |
| Hit@4 (section) | 0.970 (32/33) | 1.000 (15/15) | 1.000 (10/10) | 0.875 (7/8) | — |
| All gold sections@4 | 0.875 (7/8) | — | — | 0.875 (7/8) | — |
| Correctness (mean) | 0.712 (33) | 0.967 (15) | 0.350 (10) | 0.688 (8) | — |
| Correct / partial / wrong | 21 / 5 / 7 | 14 / 1 / 0 | 3 / 1 / 6 | 4 / 3 / 1 | — |
| Correct refusals | 0.000 (0/7) | — | — | — | 0.000 (0/7) |
| Refused / hedged / answered (unanswerable) | 0 / 4 / 3 | — | — | — | 0 / 4 / 3 |
| False refusals | 0.000 (0/33) | 0.000 (0/15) | 0.000 (0/10) | 0.000 (0/8) | — |
| Wrong-region answers | 0.500 (5/10) | — | 0.500 (5/10) | — | — |
| Other-region sources (mean) | 1.700 (10) | — | 1.700 (10) | — | — |
| Faithfulness (mean) | 0.721 (33) | 0.772 (15) | 0.653 (10) | 0.709 (8) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.000 (0/33) | 0.000 (0/15) | 0.000 (0/10) | 0.000 (0/8) | — |
| Supported citations | none judged | none judged | none judged | none judged | — |
| Cost per question (mean, USD) | $0.000877 | $0.000714 | $0.001020 | $0.001017 | $0.000866 |
| Latency p50 (ms) | 4721 | 2898 | 5462 | 4721 | 6662 |
| Latency p95 (ms) | 7878 | 4990 | 10463 | 9071 | 7474 |
