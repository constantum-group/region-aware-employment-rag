# Results: baseline on the dev set

- Version: `baseline`
- Set: `dev`
- Git commit: `d8ba386`
- Started: `2026-12-07T13:58:02.832763Z`
- Finished: `2026-12-07T14:00:53.541095Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 34 | 12 | 8 | 7 | 7 |
| Hit@4 (page) | 0.963 (26/27) | 1.000 (12/12) | 0.875 (7/8) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.926 (25/27) | 0.917 (11/12) | 0.875 (7/8) | 1.000 (7/7) | — |
| All gold sections@4 | 0.857 (6/7) | — | — | 0.857 (6/7) | — |
| Correctness (mean) | 0.778 (27) | 0.958 (12) | 0.500 (8) | 0.786 (7) | — |
| Correct / partial / wrong | 19 / 4 / 4 | 11 / 1 / 0 | 3 / 2 / 3 | 5 / 1 / 1 | — |
| Correct refusals | 0.000 (0/7) | — | — | — | 0.000 (0/7) |
| Refused / hedged / answered (unanswerable) | 0 / 6 / 1 | — | — | — | 0 / 6 / 1 |
| False refusals | 0.000 (0/27) | 0.000 (0/12) | 0.000 (0/8) | 0.000 (0/7) | — |
| Wrong-region answers | 0.000 (0/8) | — | 0.000 (0/8) | — | — |
| Other-region sources (mean) | 1.750 (8) | — | 1.750 (8) | — | — |
| Faithfulness (mean) | 0.670 (27) | 0.639 (12) | 0.603 (8) | 0.799 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.000 (0/27) | 0.000 (0/12) | 0.000 (0/8) | 0.000 (0/7) | — |
| Supported citations | none judged | none judged | none judged | none judged | — |
| Cost per question (mean, USD) | $0.000864 | $0.000736 | $0.000988 | $0.000871 | $0.000932 |
| Latency p50 (ms) | 4658 | 3467 | 4679 | 4793 | 7393 |
| Latency p95 (ms) | 8326 | 5917 | 7754 | 6908 | 8872 |
| First words p50 (ms) | 2614 | 2046 | 3026 | 2865 | 3924 |
| First words p95 (ms) | 4894 | 3812 | 4369 | 4070 | 5217 |
