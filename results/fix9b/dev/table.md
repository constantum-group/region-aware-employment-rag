# Results: fix9b on the dev set

- Version: `fix9b`
- Set: `dev`
- Git commit: `bd5aa6c`
- Started: `2026-12-08T17:39:07.136551Z`
- Finished: `2026-12-08T17:40:26.145213Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 34 | 12 | 8 | 7 | 7 |
| Hit@4 (page) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.852 (27) | 0.875 (12) | 0.750 (8) | 0.929 (7) | — |
| Correct / partial / wrong | 21 / 4 / 2 | 10 / 1 / 1 | 5 / 2 / 1 | 6 / 1 / 0 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.037 (1/27) | 0.083 (1/12) | 0.000 (0/8) | 0.000 (0/7) | — |
| Wrong-region answers | 0.000 (0/8) | — | 0.000 (0/8) | — | — |
| Other-region sources (mean) | 0.000 (8) | — | 0.000 (8) | — | — |
| Faithfulness (mean) | 0.855 (27) | 0.848 (12) | 0.854 (8) | 0.869 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Supported citations | 0.876 (183/209) | 0.918 (67/73) | 0.823 (65/79) | 0.895 (51/57) | — |
| Cost per question (mean, USD) | $0.007565 | $0.007287 | $0.009426 | $0.008291 | $0.005189 |
| Latency p50 (ms) | 2219 | 2191 | 3068 | 2502 | 1217 |
| Latency p95 (ms) | 3847 | 3231 | 4037 | 3771 | 1348 |
| First words p50 (ms) | 1148 | 1162 | 1095 | 1160 | 1136 |
| First words p95 (ms) | 1373 | 1397 | 1406 | 1234 | 1266 |
