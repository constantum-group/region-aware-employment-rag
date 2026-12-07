# Results: fix9a on the dev set

- Version: `fix9a`
- Set: `dev`
- Git commit: `5811dac`
- Started: `2026-12-07T10:31:56.162544Z`
- Finished: `2026-12-07T10:33:06.890745Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 34 | 12 | 8 | 7 | 7 |
| Hit@4 (page) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.796 (27) | 0.917 (12) | 0.625 (8) | 0.786 (7) | — |
| Correct / partial / wrong | 20 / 3 / 4 | 11 / 0 / 1 | 4 / 2 / 2 | 5 / 1 / 1 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.037 (1/27) | 0.083 (1/12) | 0.000 (0/8) | 0.000 (0/7) | — |
| Wrong-region answers | 0.000 (0/8) | — | 0.000 (0/8) | — | — |
| Other-region sources (mean) | 0.000 (8) | — | 0.000 (8) | — | — |
| Faithfulness (mean) | 0.775 (27) | 0.772 (12) | 0.744 (8) | 0.814 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Supported citations | 0.741 (143/193) | 0.792 (57/72) | 0.646 (42/65) | 0.786 (44/56) | — |
| Cost per question (mean, USD) | $0.000380 | $0.000371 | $0.000457 | $0.000424 | $0.000264 |
| Latency p50 (ms) | 2166 | 2138 | 2526 | 2311 | 1340 |
| Latency p95 (ms) | 3079 | 2504 | 3136 | 3039 | 1465 |
| First words p50 (ms) | 1314 | 1302 | 1330 | 1291 | 1311 |
| First words p95 (ms) | 1455 | 1394 | 1458 | 1351 | 1418 |
