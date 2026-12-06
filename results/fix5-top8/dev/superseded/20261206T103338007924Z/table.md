# Results: fix5-top8 on the dev set

- Version: `fix5-top8`
- Set: `dev`
- Git commit: `15e38c7`
- Started: `2026-12-06T10:19:12.027173Z`
- Finished: `2026-12-06T10:22:02.267427Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 35 | 12 | 9 | 7 | 7 |
| Hit@4 (page) | 1.000 (28/28) | 1.000 (12/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.964 (27/28) | 0.917 (11/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.857 (28) | 0.833 (12) | 0.833 (9) | 0.929 (7) | — |
| Correct / partial / wrong | 21 / 6 / 1 | 9 / 2 / 1 | 6 / 3 / 0 | 6 / 1 / 0 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.036 (1/28) | 0.083 (1/12) | 0.000 (0/9) | 0.000 (0/7) | — |
| Wrong-region answers | 0.111 (1/9) | — | 0.111 (1/9) | — | — |
| Other-region sources (mean) | 0.000 (9) | — | 0.000 (9) | — | — |
| Faithfulness (mean) | 0.861 (28) | 0.853 (12) | 0.857 (9) | 0.880 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.964 (27/28) | 0.917 (11/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| Supported citations | 0.795 (151/190) | 0.867 (52/60) | 0.786 (55/70) | 0.733 (44/60) | — |
| Cost per question (mean, USD) | $0.000746 | $0.000737 | $0.000970 | $0.000920 | $0.000298 |
| Latency p50 (ms) | 5347 | 5004 | 6244 | 6196 | 1230 |
| Latency p95 (ms) | 7473 | 6530 | 9890 | 7369 | 1725 |
