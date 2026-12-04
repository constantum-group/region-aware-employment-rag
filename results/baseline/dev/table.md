# Results: baseline on the dev set

- Version: `baseline`
- Set: `dev`
- Git commit: `cbefa6f`
- Started: `2026-12-04T14:01:15.580532Z`
- Finished: `2026-12-04T14:02:32.917838Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 15 | 5 | 4 | 3 | 3 |
| Hit@4 (page) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Hit@4 (section) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| All gold sections@4 | 1.000 (3/3) | — | — | 1.000 (3/3) | — |
| Correctness (mean) | 0.667 (12) | 0.900 (5) | 0.625 (4) | 0.333 (3) | — |
| Correct / partial / wrong | 7 / 2 / 3 | 4 / 1 / 0 | 2 / 1 / 1 | 1 / 0 / 2 | — |
| Correct refusals | 0.000 (0/3) | — | — | — | 0.000 (0/3) |
| Refused / hedged / answered (unanswerable) | 0 / 2 / 1 | — | — | — | 0 / 2 / 1 |
| False refusals | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Wrong-region answers | 0.250 (1/4) | — | 0.250 (1/4) | — | — |
| Other-region sources (mean) | 1.000 (4) | — | 1.000 (4) | — | — |
| Faithfulness (mean) | 0.660 (12) | 0.538 (5) | 0.772 (4) | 0.711 (3) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Supported citations | none judged | none judged | none judged | none judged | — |
| Cost per question (mean, USD) | $0.000901 | $0.000714 | $0.000967 | $0.001136 | $0.000891 |
| Latency p50 (ms) | 5011 | 2811 | 5230 | 6577 | 7060 |
| Latency p95 (ms) | 7927 | 4400 | 6729 | 9085 | 7286 |
