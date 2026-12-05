# Research: Ragas faithfulness for card RAG 5.3

Date: 2026-12-03. Question: can the demo use Ragas for the faithfulness metric (brief §5.5) and obey RULES.md §7 (no automatic retry, no hidden timeout, fail loudly), D-new-setup-10 (no `temperature`), D-new-libraries-06 (1 attempt for Ragas) and the call log (ARCHITECTURE.md §2.7)? The decision is D-new-metrics-03 (PROPOSED).

Labels: [verified] read in a primary source; [reported] secondary source; [unknown] no source.

## 1. Facts

### 1.1 Version and licence
- The latest Ragas release is 0.4.4, released 2026-11-14. The release before it is 0.4.3 (2026-01-13). [verified, https://pypi.org/project/ragas, 2026-12-03]
- Licence: Apache-2.0. [verified, `pyproject.toml` at v0.4.4 refers to the `LICENSE` file; repository badge, https://github.com/vibrantlabsai/ragas, 2026-12-03]
- The repository moved from `explodinggradients/ragas` to `vibrantlabsai/ragas`. [verified, https://github.com/explodinggradients/Ragas, 2026-12-03]

### 1.2 Dependencies of `ragas==0.4.4`
[verified, `pyproject.toml` at v0.4.4, https://raw.githubusercontent.com/vibrantlabsai/ragas/v0.4.4/pyproject.toml, 2026-12-03]
- Required: `numpy>=1.21.0,<3.0.0`, `datasets>=4.0.0`, `tiktoken`, `pydantic>=2.0.0`, `nest-asyncio`, `appdirs`, `diskcache>=5.6.3`, `typer`, `rich`, `openai>=1.0.0`, `tqdm`, `instructor`, `pillow>=10.4.0`, `networkx`, `scikit-network`, `requests`, `tenacity`, `langchain`, `langchain-core`, `langchain-community`, `langchain_openai`.
- `datasets` and the LangChain packages add many more packages. The number of packages in `uv.lock` and their licences are [unknown] until `uv lock` runs. D-new-review-01 requires a [verified] licence from the LICENSE file of each new runtime package.
- The project pins `openai==3.62.2` and `numpy==2.4.6`. Ragas permits these versions. The limits of `instructor` and `langchain_openai` on `openai` are [unknown] until `uv lock` runs.

### 1.3 The faithfulness method
- Score = the number of claims in the answer that the retrieved context supports, divided by the number of claims in the answer. Range 0 to 1. [verified, https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/faithfulness/, 2026-12-03; method paper: https://arxiv.org/abs/2309.15217]
- Current API (collections): `from ragas.metrics.collections import Faithfulness`; `llm = llm_factory(model, client=AsyncOpenAI())`; `await Faithfulness(llm=llm).ascore(user_input=…, response=…, retrieved_contexts=[…])`; the score is `result.value`. The legacy API (`SingleTurnSample`, `single_turn_ascore`) is deprecated and is removed in 1.0. [verified, same docs page, 2026-12-03]
- Two model calls for each answer: (1) `StatementGeneratorPrompt` splits the answer into standalone statements (one few-shot example); (2) `NLIStatementPrompt` gives each statement a verdict 1 or 0 against the joined contexts, with a reason (one few-shot example). [verified, `metrics/collections/faithfulness/metric.py` and `util.py` at v0.4.4, 2026-12-03]
- The contexts are joined with `"\n".join(retrieved_contexts)`. [verified, `metric.py` at v0.4.4]
- An answer with no statements gives `NaN`, not an error. A missing `response`, `user_input` or `retrieved_contexts` gives `ValueError`. [verified, `metric.py` at v0.4.4]

### 1.4 The model client of Ragas (`llm_factory`, `InstructorLLM`)
[verified, `src/ragas/llms/base.py` at v0.4.4, 2026-12-03]
- `llm_factory` uses the `instructor` library: `instructor.from_openai(client, mode=instructor.Mode.JSON)` when no mode is given.
- The calls use `client.chat.completions.create(...)` (Chat Completions). Ragas has no Responses API path. Our judge client uses the Responses API (D-new-metrics-02, item 7). The model page of `gpt-6-luna` lists both APIs (D-new-metrics-02, item 7).
- Default model arguments: `temperature 0.01`, `top_p 0.1`, `max_tokens 1024`. Extra keyword arguments of `llm_factory` go into each `create` call.
- For a model name that matches `gpt-5` to `gpt-19` (and o1 to o9), Ragas sets `temperature` to 1.0, removes `top_p`, and renames `max_tokens` to `max_completion_tokens`. So `gpt-6-luna` gets `temperature=1.0`. D-new-setup-10 says "no `temperature` key". [verified for the code; the answer of `gpt-6-luna` to `temperature=1.0` on Chat Completions is unknown]
- Ragas does not read the token usage of a response and does not return it. So Ragas cannot write the call log by itself.
- `llm_factory` checks only that the client has a `chat.completions.create` method (or `messages.create`), not its class. So a wrapper object around our OpenAI client is accepted. [verified for the check; a full run with a wrapper is not tested]
- `llm_factory(..., cache=…)` can cache replies (for example `DiskCacheBackend()`).
- The retry of `RunConfig` (10 tries by default, D-new-libraries-06) applies only to the legacy `LangchainLLMWrapper` path, not to `InstructorLLM`.

### 1.5 Hidden retries in `instructor`
- `Instructor.create` and `AsyncInstructor.create` have the default `max_retries=3`. [verified, `instructor/v2/core/client.py` on the `main` branch, https://github.com/567-labs/instructor, 2026-12-03; the value at the version that `uv lock` selects is not checked yet]
- These retries send the request again when the reply does not parse or does not validate (a "reask"). An exhausted SDK error (rate limit, connection, server) is not retried by `instructor`. [verified, https://python.useinstructor.com/concepts/retrying/, 2026-12-03]
- Ragas does not set `max_retries` in its `create` calls. So, with no change, a reply that does not parse gives up to 3 more paid calls. This is not permitted (RULES.md §7). Because extra keyword arguments go into each `create` call (§1.4), `llm_factory(..., max_retries=0)` probably stops it. [unknown until a unit test with a fake client shows exactly one call for a bad reply]

### 1.6 Telemetry
- Ragas sends usage events by default to `https://t.explodinggradients.com` (event type, a user id from a local `uuid.json`, the Ragas version, the metric names, the provider and model name, the number of requests). Errors of this send are ignored. [verified, `src/ragas/_analytics.py` at v0.4.4, 2026-12-03]
- `RAGAS_DO_NOT_TRACK=true` stops it. [verified, same file]

## 2. Options

| | A: Ragas 0.4.4 with our client wrapper | B: the same claim check on our judge |
|---|---|---|
| What | `Faithfulness` of `ragas.metrics.collections`. Our object wraps the OpenAI client: one call log line for each call (§2.7), our cache, `max_retries=0` on the SDK client and on `instructor`. | Two new judge-core functions (statements, verdicts) and two prompts. The judge client of §2.19 (Responses API, cache, call log, no retry). |
| Brief §5.5 ("Ragas") | Yes | No: the README says "the Ragas method, on our judge" |
| New packages | `ragas` and many transitive packages (§1.2); licence check of each | None |
| Retries | `instructor` default 3: must be set to 0 and tested (§1.5) | None (the judge core has none) |
| `temperature` | Ragas sends 1.0 for `gpt-6-luna` (§1.4) | None (D-new-setup-10) |
| API | Chat Completions | Responses API (the same as the other judge metrics) |
| Telemetry | On by default: the code must stop if `RAGAS_DO_NOT_TRACK` is not `true` | None |
| Cost on dev | 2 calls for each answerable question: 24 calls | The same: 24 calls |
| Work | The wrapper, its tests (one call for a bad reply, call log line, cache), the licence table | Two prompts, two core functions, their tests (isolated component, RULES.md §6) |

### Weak points of A
- The size of the dependency tree, and a licence check of each package (D-new-review-01).
- A Ragas upgrade can change the prompts or the parameter mapping. The pin `ragas==0.4.4` stops this, but the demo then uses an old version later.
- Two judge APIs (Responses for the other metrics, Chat Completions for faithfulness).

### Weak points of B
- The brief and the card say "Ragas". A client who uses Ragas cannot compare our number with their number directly.
- We must write and check two prompts ourselves.

## 3. Tests that can show the choice is wrong
- A: `uv lock` with `ragas==0.4.4` fails with the pins of `pyproject.toml`, or a new package has a licence that does not permit commercial use, or a unit test with a fake client shows more than one call for a reply that does not parse with `max_retries=0`, or the model test shows that `gpt-6-luna` refuses `temperature=1.0` on Chat Completions.
- B: on dev, the hand check of RAG 5.9 finds that our verdicts disagree with the owner on 3 or more of 12 answerable answers.
