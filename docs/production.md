# Production behaviour of the app

Card RAG 9.5. This file gives what the local app does to be usable (streaming, retries), and what a production system needs in addition. The measured versions (`baseline`, `fixed`, tag `fixed-v1`; `fixed-v2`, tag `fixed-v2`) and their numbers do not change: the eval calls `answer()`, which has no stream and no retry (`ARCHITECTURE.md` §2.2).

## 1. What the app does now

### 1.1 Streaming
- The page asks `POST /ask/stream` (`ARCHITECTURE.md` §2.37). The source cards show after the retrieval. Then the page shows "Thinking…". Then the answer text shows while the model writes it.
- The answer call is 99.6% of the time of a question (`eval/ablation.md` §2.5). The answer model thinks before it writes (about 80% of its output tokens), and the thinking is not sent. So streaming shows the sources early, but it does not make the first words of the answer come much earlier than the end of the thinking.
- Measured on the real app (T-stream-06, one GB question, version `fixed`, the question embedding in the cache) [run, `logs/commands/215-check.txt`, 2026-12-06]: the sources at 27 ms, the first words at 4,511 ms, the full answer at 4,860 ms (17 text pieces). So the first words come about 0.35 s before the end, not after about 1 s (the goal of card RAG 9.5): the thinking takes most of the time. A lower thinking effort was measured as `fix6` and dropped (`eval/ablation.md` §2.7); it would also change the measured version.
- `fixed-v2` (Claude Sonnet 5.5 with no thinking, card RAG 12.8) removes the thinking time. On `test-v2` the eval runner measured the first words at p50 1,516 ms and p95 1,869 ms, against 5,246 ms and 8,280 ms for `fixed` [run, `results/fixed-v2/test-v2/table.md`, `results/fixed/test-v2/table.md`, 2026-12-08]. The owner selected `fixed-v2` as the fixed version of the demo (D-new-fixedv2-12). Card RAG 12.10 adds it to `config/app.yaml` (`app_versions: [baseline, fixed, fixed-v2]`) and to the page: it is the first choice, the side-by-side choice is `baseline` and `fixed-v2`, and its wait text after the sources is "Writing the answer…", because it does not think (D-new-app-12). Measured in the app (L-app-06, owner's laptop, Linux, new GB questions; sources / first words / full answer, ms): the first question after the start, `fixed-v2` 2,849 / 4,346 / 5,395 (the slow first embedding call, below); on the page, side by side 954 / 2,516 / 3,279, and alone 220 / 1,488 / 3,859 [run, `logs/commands/48-03-live.txt`, TESTS.md L-app-06, 2026-12-10]. A long answer can cost more than USD 0.01 (`$0.010751` for an answer of 13 points).
- After the start or an idle period, the first question showed its sources after 1.9 to 2.4 s and the second after 0.6 to 1.0 s; the next ones after 0.2 to 0.4 s. The time is in the OpenAI embedding call of the question, also on a connection that is already open. A free request at the start was not tested within the 5-s keep-alive of the SDK (card RAG 12.9, `ARCHITECTURE.md` §2.39, L-app-05) [run, contributor's laptop, Windows, 2026-12-09].
- Streaming does not change the cost or the total time of an answer.

### 1.2 Retries
- The stream route of the app (`POST /ask/stream`, which the page uses) retries a model API call (the question embedding, the answer) after a connection error, HTTP 429 or HTTP 5xx: 2 retries, with waits of 1 s and 2 s (`config/app.yaml`, `ARCHITECTURE.md` §5.6). Each retry writes a WARNING log line.
- The app does not retry a timeout (120 s, `api_timeout_seconds`), and it does not retry in the middle of a stream (the text was already sent).
- `POST /ask` calls `answer()` and does not retry.
- The eval, the score and the command line do not retry (RULES.md §7 of the project). A failed call stops the run, so a number in a table never hides a failed call.

## 2. What a production system needs in addition

| Item | Why | What to add |
|---|---|---|
| Monitoring of latency | The answer call is almost all of the time, and the model provider can become slow. | A dashboard of p50 and p95 latency for each answer, and the time to the first text; an alert when p95 is more than the target (the test run: p95 9,489 ms for `fixed`; `test-v2`: p95 9,328 ms for `fixed`, 4,079 ms for `fixed-v2`). |
| Monitoring of cost | Each answer is paid (about USD 0.0008 for `fixed` on the test set; USD 0.0077 for `fixed-v2` on `test-v2`, about 1,300 answers for USD 10). | The cost of each day from the call log (`logs/calls.jsonl`, `make costs`); a spending limit on each API key (the demo keys have USD 10 a month); an alert near the limit. |
| Monitoring of refusals | A rise of "This isn't covered by these documents." shows a retrieval problem or a change of the documents. The test run had 2 false refusals in 33 answerable questions. | The share of refused answers for each day, and a sample of refused questions for a person to read. |
| Monitoring of retries and errors | Many retries show a provider problem before the users see errors. | The count of the WARNING lines of `ragdemo.retry` and of the error events, for each hour. |
| A cache for repeated questions | The same question gets the same sources; a second paid answer call is not necessary. | A cache of the answer for each (question, region, version, document version), with a time limit. The demo app has no cache, so each question costs money. |
| A new eval when the documents change | GOV.UK and nidirect change their guidance; an answer can then be out of date, and the gold answers of the question sets also change. | A scheduled fetch of the pages; when a page changes, a new index and a new eval run on a new frozen test set (the frozen test set of this demo ran only for `baseline` and `fixed`). |
| A new eval when the model changes | A new model snapshot changes the answers and the thinking time. | A pinned model name (the demo pins `claude-haiku-5-5`), and an eval run before each change of the model or of `answer_effort`. |
| Access and a public endpoint | The demo binds only to `127.0.0.1` (PLAN.md R-15). | Authentication, a rate limit for each user, and HTTPS in front of the app. |
| Load | The demo app loads each version one time at the start (card RAG 12.3, `ARCHITECTURE.md` §2.39) and runs in one process. | More than one worker process; a new start of the app (or a reload) after a new index. |
| Logs and personal data | A question can hold personal details. | A retention period for the logs of the questions, and no question text in the metrics. |
