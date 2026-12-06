# Results: fix5-top8 on the dev set

- Version: `fix5-top8`
- Set: `dev`
- Git commit: `15e38c7`
- Started: `2026-12-06T10:47:08.593013Z`
- Finished: `2026-12-06T10:49:57.087204Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 35 | 12 | 9 | 7 | 7 |
| Hit@4 (page) | 1.000 (28/28) | 1.000 (12/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.964 (27/28) | 0.917 (11/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.839 (28) | 0.875 (12) | 0.722 (9) | 0.929 (7) | — |
| Correct / partial / wrong | 21 / 5 / 2 | 10 / 1 / 1 | 5 / 3 / 1 | 6 / 1 / 0 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.036 (1/28) | 0.083 (1/12) | 0.000 (0/9) | 0.000 (0/7) | — |
| Wrong-region answers | 0.111 (1/9) | — | 0.111 (1/9) | — | — |
| Other-region sources (mean) | 0.000 (9) | — | 0.000 (9) | — | — |
| Faithfulness (mean) | 0.836 (28) | 0.830 (12) | 0.906 (9) | 0.756 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.964 (27/28) | 0.917 (11/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| Supported citations | 0.856 (154/180) | 0.978 (44/45) | 0.805 (66/82) | 0.830 (44/53) | — |
| Cost per question (mean, USD) | $0.000732 | $0.000664 | $0.001035 | $0.000892 | $0.000300 |
| Latency p50 (ms) | 5037 | 4295 | 6399 | 5897 | 1257 |
| Latency p95 (ms) | 8492 | 6135 | 9895 | 7705 | 1748 |
