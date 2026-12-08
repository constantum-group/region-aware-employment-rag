# Results: fix9b on the dev set

- Version: `fix9b`
- Set: `dev`
- Git commit: `bd5aa6c`
- Started: `2026-12-08T15:44:43.671304Z`
- Finished: `2026-12-08T15:46:06.432022Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 34 | 12 | 8 | 7 | 7 |
| Hit@4 (page) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.833 (27) | 0.792 (12) | 0.812 (8) | 0.929 (7) | — |
| Correct / partial / wrong | 20 / 5 / 2 | 9 / 1 / 2 | 5 / 3 / 0 | 6 / 1 / 0 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.037 (1/27) | 0.083 (1/12) | 0.000 (0/8) | 0.000 (0/7) | — |
| Wrong-region answers | 0.000 (0/8) | — | 0.000 (0/8) | — | — |
| Other-region sources (mean) | 0.000 (8) | — | 0.000 (8) | — | — |
| Faithfulness (mean) | 0.846 (27) | 0.806 (12) | 0.882 (8) | 0.876 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Supported citations | 0.862 (200/232) | 0.890 (73/82) | 0.787 (70/89) | 0.934 (57/61) | — |
| Cost per question (mean, USD) | $0.007745 | $0.007365 | $0.009815 | $0.008585 | $0.005189 |
| Latency p50 (ms) | 2485 | 2292 | 3060 | 2830 | 1209 |
| Latency p95 (ms) | 3833 | 3419 | 4443 | 3578 | 1392 |
| First words p50 (ms) | 1130 | 1136 | 992 | 1148 | 1197 |
| First words p95 (ms) | 1418 | 1408 | 1509 | 1200 | 1354 |
