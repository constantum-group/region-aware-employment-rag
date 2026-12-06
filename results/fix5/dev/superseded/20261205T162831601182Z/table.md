# Results: fix5 on the dev set

- Version: `fix5`
- Set: `dev`
- Git commit: `e45810b`
- Started: `2026-12-05T16:22:19.677049Z`
- Finished: `2026-12-05T16:23:35.611282Z`
- Forced: `true`

| Metric | overall | single | trap | multi | unanswerable |
|---|---:|---:|---:|---:|---:|
| Questions | 15 | 5 | 4 | 3 | 3 |
| Hit@4 (page) | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Hit@4 (section) | 0.917 (11/12) | 1.000 (5/5) | 0.750 (3/4) | 1.000 (3/3) | — |
| All gold sections@4 | 0.667 (2/3) | — | — | 0.667 (2/3) | — |
| Correctness (mean) | 0.583 (12) | 0.900 (5) | 0.250 (4) | 0.500 (3) | — |
| Correct / partial / wrong | 6 / 2 / 4 | 4 / 1 / 0 | 1 / 0 / 3 | 1 / 1 / 1 | — |
| Correct refusals | 1.000 (3/3) | — | — | — | 1.000 (3/3) |
| Refused / hedged / answered (unanswerable) | 3 / 0 / 0 | — | — | — | 3 / 0 / 0 |
| False refusals | 0.000 (0/12) | 0.000 (0/5) | 0.000 (0/4) | 0.000 (0/3) | — |
| Wrong-region answers | 0.000 (0/4) | — | 0.000 (0/4) | — | — |
| Other-region sources (mean) | 0.000 (4) | — | 0.000 (4) | — | — |
| Faithfulness (mean) | 0.829 (12) | 0.826 (5) | 0.838 (4) | 0.823 (3) | — |
| No faithfulness value | 0 | 0 | 0 | 0 | — |
| Answers with a citation | 1.000 (12/12) | 1.000 (5/5) | 1.000 (4/4) | 1.000 (3/3) | — |
| Supported citations | 0.823 (65/79) | 0.920 (23/25) | 0.750 (24/32) | 0.818 (18/22) | — |
| Cost per question (mean, USD) | $0.000656 | $0.000661 | $0.000883 | $0.000810 | $0.000193 |
| Latency p50 (ms) | 5441 | 4891 | 6848 | 6045 | 1334 |
| Latency p95 (ms) | 7718 | 5806 | 7647 | 7699 | 1366 |
