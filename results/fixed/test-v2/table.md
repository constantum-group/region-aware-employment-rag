# Results: fixed on the test-v2 set

- Version: `fixed`
- Set: `test-v2`
- Git commit: `17e39d3`
- Started: `2026-12-08T20:34:28.468858Z`
- Finished: `2026-12-08T20:38:20.229768Z`
- Forced: `false`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 40 | 15 | 10 | 8 | 7 |
| Hit@4 (page) | 1.000 (33/33) | 1.000 (15/15) | 1.000 (10/10) | 1.000 (8/8) | — |
| Hit@4 (section) | 1.000 (33/33) | 1.000 (15/15) | 1.000 (10/10) | 1.000 (8/8) | — |
| All gold sections@4 | 0.875 (7/8) | — | — | 0.875 (7/8) | — |
| Correctness (mean) | 0.848 (33) | 0.900 (15) | 0.800 (10) | 0.812 (8) | — |
| Correct / partial / wrong | 24 / 8 / 1 | 12 / 3 / 0 | 7 / 2 / 1 | 5 / 3 / 0 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.000 (0/33) | 0.000 (0/15) | 0.000 (0/10) | 0.000 (0/8) | — |
| Wrong-region answers | 0.000 (0/10) | — | 0.000 (0/10) | — | — |
| Other-region sources (mean) | 0.000 (10) | — | 0.000 (10) | — | — |
| Faithfulness (mean) | 0.757 (33) | 0.700 (15) | 0.718 (10) | 0.911 (8) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 1.000 (33/33) | 1.000 (15/15) | 1.000 (10/10) | 1.000 (8/8) | — |
| Supported citations | 0.810 (158/195) | 0.854 (41/48) | 0.726 (61/84) | 0.889 (56/63) | — |
| Cost per question (mean, USD) | $0.000779 | $0.000702 | $0.001042 | $0.000995 | $0.000325 |
| Latency p50 (ms) | 5696 | 4793 | 8034 | 7595 | 1982 |
| Latency p95 (ms) | 9328 | 7287 | 9438 | 9467 | 2292 |
| First words p50 (ms) | 5246 | 4368 | 7138 | 6802 | 1933 |
| First words p95 (ms) | 8280 | 6840 | 8282 | 8328 | 2256 |
