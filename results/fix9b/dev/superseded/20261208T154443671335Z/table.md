# Results: fix9b on the dev set

- Version: `fix9b`
- Set: `dev`
- Git commit: `5811dac`
- Started: `2026-12-07T12:07:33.011311Z`
- Finished: `2026-12-07T12:09:02.441845Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 34 | 12 | 8 | 7 | 7 |
| Hit@4 (page) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.870 (27) | 0.917 (12) | 0.750 (8) | 0.929 (7) | — |
| Correct / partial / wrong | 23 / 1 / 3 | 11 / 0 / 1 | 6 / 0 / 2 | 6 / 1 / 0 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.037 (1/27) | 0.083 (1/12) | 0.000 (0/8) | 0.000 (0/7) | — |
| Wrong-region answers | 0.000 (0/8) | — | 0.000 (0/8) | — | — |
| Other-region sources (mean) | 0.000 (8) | — | 0.000 (8) | — | — |
| Faithfulness (mean) | 0.839 (27) | 0.806 (12) | 0.873 (8) | 0.857 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Supported citations | 0.858 (200/233) | 0.914 (74/81) | 0.807 (71/88) | 0.859 (55/64) | — |
| Cost per question (mean, USD) | $0.007704 | $0.007351 | $0.009728 | $0.008513 | $0.005189 |
| Latency p50 (ms) | 2617 | 2462 | 3274 | 3032 | 1454 |
| Latency p95 (ms) | 3890 | 3628 | 4389 | 3710 | 1609 |
| First words p50 (ms) | 1190 | 1190 | 1102 | 1228 | 1285 |
| First words p95 (ms) | 1440 | 1285 | 1251 | 1377 | 1520 |
