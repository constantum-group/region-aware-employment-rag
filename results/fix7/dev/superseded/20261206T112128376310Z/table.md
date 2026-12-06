# Results: fix7 on the dev set

- Version: `fix7`
- Set: `dev`
- Git commit: `1c07c47`
- Started: `2026-12-06T11:06:03.860393Z`
- Finished: `2026-12-06T11:09:16.482954Z`
- Forced: `false`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 35 | 12 | 9 | 7 | 7 |
| Hit@4 (page) | 1.000 (28/28) | 1.000 (12/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.964 (27/28) | 0.917 (11/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.857 (28) | 0.917 (12) | 0.722 (9) | 0.929 (7) | — |
| Correct / partial / wrong | 22 / 4 / 2 | 11 / 0 / 1 | 5 / 3 / 1 | 6 / 1 / 0 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.036 (1/28) | 0.083 (1/12) | 0.000 (0/9) | 0.000 (0/7) | — |
| Wrong-region answers | 0.000 (0/9) | — | 0.000 (0/9) | — | — |
| Other-region sources (mean) | 0.000 (9) | — | 0.000 (9) | — | — |
| Faithfulness (mean) | 0.869 (28) | 0.855 (12) | 0.928 (9) | 0.818 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.964 (27/28) | 0.917 (11/12) | 1.000 (9/9) | 1.000 (7/7) | — |
| Supported citations | 0.795 (175/220) | 0.863 (63/73) | 0.714 (60/84) | 0.825 (52/63) | — |
| Cost per question (mean, USD) | $0.000827 | $0.000787 | $0.001121 | $0.001032 | $0.000312 |
| Latency p50 (ms) | 6117 | 5646 | 7836 | 6845 | 1202 |
| Latency p95 (ms) | 9544 | 7041 | 9931 | 8640 | 1563 |
