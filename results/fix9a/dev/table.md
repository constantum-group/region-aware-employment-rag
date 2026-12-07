# Results: fix9a on the dev set

- Version: `fix9a`
- Set: `dev`
- Git commit: `5811dac`
- Started: `2026-12-07T10:46:08.972448Z`
- Finished: `2026-12-07T10:47:18.020699Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 34 | 12 | 8 | 7 | 7 |
| Hit@4 (page) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.870 (27) | 0.917 (12) | 0.812 (8) | 0.857 (7) | — |
| Correct / partial / wrong | 23 / 1 / 3 | 11 / 0 / 1 | 6 / 1 / 1 | 6 / 0 / 1 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.000 (0/27) | 0.000 (0/12) | 0.000 (0/8) | 0.000 (0/7) | — |
| Wrong-region answers | 0.000 (0/8) | — | 0.000 (0/8) | — | — |
| Other-region sources (mean) | 0.000 (8) | — | 0.000 (8) | — | — |
| Faithfulness (mean) | 0.763 (27) | 0.708 (12) | 0.864 (8) | 0.743 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Supported citations | 0.774 (154/199) | 0.829 (58/70) | 0.711 (54/76) | 0.792 (42/53) | — |
| Cost per question (mean, USD) | $0.000382 | $0.000369 | $0.000472 | $0.000419 | $0.000263 |
| Latency p50 (ms) | 2034 | 1878 | 2474 | 2298 | 1310 |
| Latency p95 (ms) | 3056 | 2557 | 3262 | 2898 | 1384 |
| First words p50 (ms) | 1250 | 1228 | 1240 | 1264 | 1267 |
| First words p95 (ms) | 1383 | 1444 | 1326 | 1352 | 1295 |
