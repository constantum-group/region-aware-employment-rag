# Results: fixed on the dev set

- Version: `fixed`
- Set: `dev`
- Git commit: `086a22e`
- Started: `2026-12-07T08:32:36.393626Z`
- Finished: `2026-12-07T08:35:52.463266Z`
- Forced: `false`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 34 | 12 | 8 | 7 | 7 |
| Hit@4 (page) | 1.000 (27/27) | 1.000 (12/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Hit@4 (section) | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| All gold sections@4 | 1.000 (7/7) | — | — | 1.000 (7/7) | — |
| Correctness (mean) | 0.852 (27) | 0.917 (12) | 0.750 (8) | 0.857 (7) | — |
| Correct / partial / wrong | 22 / 2 / 3 | 11 / 0 / 1 | 5 / 2 / 1 | 6 / 0 / 1 | — |
| Correct refusals | 1.000 (7/7) | — | — | — | 1.000 (7/7) |
| Refused / hedged / answered (unanswerable) | 7 / 0 / 0 | — | — | — | 7 / 0 / 0 |
| False refusals | 0.037 (1/27) | 0.083 (1/12) | 0.000 (0/8) | 0.000 (0/7) | — |
| Wrong-region answers | 0.125 (1/8) | — | 0.125 (1/8) | — | — |
| Other-region sources (mean) | 0.000 (8) | — | 0.000 (8) | — | — |
| Faithfulness (mean) | 0.886 (27) | 0.859 (12) | 0.941 (8) | 0.868 (7) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.963 (26/27) | 0.917 (11/12) | 1.000 (8/8) | 1.000 (7/7) | — |
| Supported citations | 0.858 (218/254) | 0.896 (69/77) | 0.860 (98/114) | 0.810 (51/63) | — |
| Cost per question (mean, USD) | $0.000834 | $0.000773 | $0.001203 | $0.001040 | $0.000312 |
| Latency p50 (ms) | 5946 | 5532 | 8157 | 7827 | 1750 |
| Latency p95 (ms) | 9917 | 7423 | 11024 | 9131 | 1875 |
