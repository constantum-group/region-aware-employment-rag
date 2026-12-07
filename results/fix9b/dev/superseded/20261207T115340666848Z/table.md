# Results: fix9b on the dev set

- Version: `fix9b`
- Set: `dev`
- Git commit: `5811dac`
- Started: `2026-12-07T11:39:42.743410Z`
- Finished: `2026-12-07T11:41:11.788244Z`
- Forced: `false`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 34 | 12 | 8 | 7 | 7 |
| Hit@4 (page) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.907 (27) | 0.917 (12) | 0.875 (8) | 0.929 (7) | — |
| Correct / partial / wrong | 23 / 3 / 1 | 11 / 0 / 1 | 6 / 2 / 0 | 6 / 1 / 0 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.037 (1/27) | 0.083 (1/12) | 0.000 (0/8) | 0.000 (0/7) | — |
| Wrong-region answers | 0.000 (0/8) | — | 0.000 (0/8) | — | — |
| Other-region sources (mean) | 0.000 (8) | — | 0.000 (8) | — | — |
| Faithfulness (mean) | 0.839 (27) | 0.822 (12) | 0.881 (8) | 0.821 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Supported citations | 0.829 (184/222) | 0.896 (69/77) | 0.716 (63/88) | 0.912 (52/57) | — |
| Cost per question (mean, USD) | $0.007613 | $0.007280 | $0.009681 | $0.008245 | $0.005189 |
| Latency p50 (ms) | 2687 | 2716 | 3322 | 2683 | 1387 |
| Latency p95 (ms) | 4083 | 3821 | 4101 | 3928 | 1636 |
| First words p50 (ms) | 1095 | 1170 | 962 | 933 | 1257 |
| First words p95 (ms) | 1432 | 1592 | 1348 | 1351 | 1429 |
