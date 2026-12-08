# Results: fix10 on the dev set

- Version: `fix10`
- Set: `dev`
- Git commit: `bd5aa6c`
- Started: `2026-12-08T16:32:16.210133Z`
- Finished: `2026-12-08T16:33:38.005845Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 34 | 12 | 8 | 7 | 7 |
| Hit@4 (page) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Hit@4 (section) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.944 (27) | 1.000 (12) | 0.812 (8) | 1.000 (7) | — |
| Correct / partial / wrong | 25 / 1 / 1 | 12 / 0 / 0 | 6 / 1 / 1 | 7 / 0 / 0 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.000 (0/27) | 0.000 (0/12) | 0.000 (0/8) | 0.000 (0/7) | — |
| Wrong-region answers | 0.000 (0/8) | — | 0.000 (0/8) | — | — |
| Other-region sources (mean) | 0.000 (8) | — | 0.000 (8) | — | — |
| Faithfulness (mean) | 0.853 (27) | 0.856 (12) | 0.860 (8) | 0.838 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Supported citations | 0.872 (197/226) | 0.923 (72/78) | 0.810 (68/84) | 0.891 (57/64) | — |
| Cost per question (mean, USD) | $0.007564 | $0.007241 | $0.009303 | $0.008515 | $0.005180 |
| Latency p50 (ms) | 2479 | 2354 | 3146 | 2899 | 1255 |
| Latency p95 (ms) | 3841 | 3047 | 3850 | 3671 | 1340 |
| First words p50 (ms) | 1120 | 1117 | 1054 | 1077 | 1182 |
| First words p95 (ms) | 1516 | 1549 | 1479 | 1213 | 1290 |
