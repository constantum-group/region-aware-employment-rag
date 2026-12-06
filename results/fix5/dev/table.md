# Results: fix5 on the dev set

- Version: `fix5`
- Set: `dev`
- Git commit: `e45810b`
- Started: `2026-12-05T16:28:31.601149Z`
- Finished: `2026-12-05T16:34:14.643581Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 15 | 5 | 4 | 3 | 3 |
| Hit@4 (page) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Hit@4 (section) | 0.917 (11/12) | 1.000 (5/5) | 0.750 (3/4) | 1.000 (3/3) | — |
| All gold sections@4 | 0.667 (2/3) | — | — | 0.667 (2/3) | — |
| Correctness (mean) | 0.750 (12) | 1.000 (5) | 0.500 (4) | 0.667 (3) | — |
| Correct / partial / wrong | 9 / 0 / 3 | 5 / 0 / 0 | 2 / 0 / 2 | 2 / 0 / 1 | — |
| Correct refusals | 1.000 (3/3) | — | — | — | 1.000 (3/3) |
| Refused / hedged / answered (unanswerable) | 3 / 0 / 0 | — | — | — | 3 / 0 / 0 |
| False refusals | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Wrong-region answers | 0.000 (0/4) | — | 0.000 (0/4) | — | — |
| Other-region sources (mean) | 0.000 (4) | — | 0.000 (4) | — | — |
| Faithfulness (mean) | 0.847 (12) | 0.813 (5) | 0.915 (4) | 0.815 (3) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Supported citations | 0.734 (69/94) | 0.839 (26/31) | 0.655 (19/29) | 0.706 (24/34) | — |
| Cost per question (mean, USD) | $0.000696 | $0.000736 | $0.000880 | $0.000885 | $0.000193 |
| Latency p50 (ms) | 5763 | 5389 | 6304 | 6842 | 1279 |
| Latency p95 (ms) | 7968 | 7095 | 8403 | 7551 | 1306 |
