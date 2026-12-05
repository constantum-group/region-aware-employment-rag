# Results: fix1 on the dev set

- Version: `fix1`
- Set: `dev`
- Git commit: `4b11b43`
- Started: `2026-12-05T14:01:02.838646Z`
- Finished: `2026-12-05T14:02:06.766427Z`
- Forced: `false`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 15 | 5 | 4 | 3 | 3 |
| Hit@4 (page) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Hit@4 (section) | 0.917 (11/12) | 1.000 (5/5) | 0.750 (3/4) | 1.000 (3/3) | — |
| All gold sections@4 | 0.000 (0/3) | — | — | 0.000 (0/3) | — |
| Correctness (mean) | 0.708 (12) | 1.000 (5) | 0.375 (4) | 0.667 (3) | — |
| Correct / partial / wrong | 8 / 1 / 3 | 5 / 0 / 0 | 1 / 1 / 2 | 2 / 0 / 1 | — |
| Correct refusals | 0.000 (0/3) | — | — | — | 0.000 (0/3) |
| Refused / hedged / answered (unanswerable) | 0 / 2 / 1 | — | — | — | 0 / 2 / 1 |
| False refusals | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Wrong-region answers | 0.000 (0/4) | — | 0.000 (0/4) | — | — |
| Other-region sources (mean) | 1.000 (4) | — | 1.000 (4) | — | — |
| Faithfulness (mean) | 0.531 (12) | 0.477 (5) | 0.530 (4) | 0.622 (3) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Supported citations | none judged | none judged | none judged | none judged | — |
| Cost per question (mean, USD) | $0.000484 | $0.000327 | $0.000502 | $0.000618 | $0.000590 |
| Latency p50 (ms) | 3962 | 3402 | 3898 | 5364 | 5999 |
| Latency p95 (ms) | 6427 | 3500 | 4359 | 7141 | 6033 |
