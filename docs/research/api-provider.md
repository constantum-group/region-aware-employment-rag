# API provider and model choice for the RAG demo

Status: research note. All sources were checked on 2026-11-27. The prices, the pinning statement, the OpenAI spend limit and the Haiku 5.5 sampling note were read again in the primary source on 2026-11-27. Labels: [verified] = read in a primary source; [reported] = secondary source; [unknown] = not found. Source numbers [Sn] refer to "## Sources".

## Result

1. **Recommended (two providers):** embeddings = OpenAI `text-embedding-3-small`; answers = Anthropic `claude-haiku-5-5`; judge and Ragas LLM = OpenAI `gpt-6.1-terra`. Use one OpenAI project and one Anthropic non-default workspace, each with a hard monthly spend limit.
2. **Reason:** Anthropic states that every Claude model ID is a pinned snapshot [verified S9]. The answer model is the part that you cannot re-run later. You can re-judge stored answers at any time, so the judge can sit on the provider with the weaker pinning statement.
3. **Alternative:** swap the roles. Answers = OpenAI `gpt-6-luna`; judge = Anthropic `claude-sonnet-5-5`; embeddings stay on OpenAI.
4. Estimated total cost: about USD 12 (recommended) or USD 30 (alternative), before a safety margin.

## Options

| Criterion | OpenAI | Gemini Developer API | Mistral | Cohere | Anthropic + Voyage |
|---|---|---|---|---|---|
| Embedding model | `text-embedding-3-small`, `text-embedding-3-large` [verified S2] | `gemini-embedding-2` [verified S12] | Mistral Embed (API ID [unknown]) [verified S18] | Embed (version and ID [unknown]) | Voyage `voyage-4`, `voyage-4-lite` [verified S15] |
| Answer / judge models | `gpt-6-luna`, `gpt-6.1-terra`, `gpt-6.2-sol` [verified S2, S3] | `gemini-3.5-flash-lite`, `gemini-3.8-flash` (stable) [verified S13] | Mistral Small 4, Mistral Large 4 [verified S18] | Command A (price not public) [verified S20] | `claude-haiku-5-5`, `claude-sonnet-5-5` [verified S9] |
| Embedding price / 1M | 0.02 / 0.13 [verified S1] | 0.20; batch 0.10 [verified S12] | 0.10 [verified S18] | [unknown] | 0.06 (`voyage-4`), 0.02 (lite); 200M free tokens; batch 33% off [verified S15] |
| Chat price in / out / cached, per 1M | luna 0.10 / 0.50 / 0.01; terra 1.00 / 5.00 / 0.05 [verified S1] | flash-lite 0.30 / 2.50 / 0.03 [verified S12] | Small 4 0.15 / 0.60; Large 4 0.70 / 2.10 / 0.07 [verified S18] | [unknown] | Haiku 5.5 0.10 / 0.50 / 0.01 (prompts up to 100k); Sonnet 5.5 2 / 10 / 0.10 [verified S8] |
| Batch discount | 50% (luna 0.05 / 0.25) [verified S1] | 50% [verified S12] | [unknown] | [unknown] | 50% [verified S8] |
| Hard monthly cap per project | Yes, project hard limit [verified S4] | Yes, but "experimental", about 10 min overage [verified S11] | Yes, workspace limit [verified S19] | Not found [unknown] | Yes, workspace limit [verified S10]; Voyage: not found [unknown] |
| Armenia supported | Yes [verified S5] | Yes [verified S14] | [unknown] | [unknown] | Anthropic yes [verified S16]; Voyage [unknown] |
| No training on API data by default | Yes [verified S6] | Paid tier yes [verified S12, S17] | Opt-out toggle exists; default [unknown] | [unknown] | Yes [verified S7] |
| JSON schema output | Yes [verified S3] | Yes [verified S13] | [unknown] | [unknown] | Yes, stable [verified S21] |
| Deprecation notice | GA: at least 6 months [verified S22] | Stable: date "earliest possible"; preview: at least 2 weeks [verified S13, S23] | [unknown] | [unknown] | At least 60 days; Haiku 5.5 not before 2027-10-07 [verified S24] |
| Ragas LLM / embeddings | Native / native [verified S25, S26] | Native / native [verified S27] | Native LLM; embeddings via LiteLLM [unknown] | Native LLM; embeddings via LiteLLM [verified S25, S26] | Native LLM [verified S25]; Voyage embeddings: not named [unknown] |
| Python SDK licence | Apache-2.0 [verified S28] | Apache-2.0 [verified S29] | Apache-2.0 [verified S30] | MIT [verified S31] | Apache-2.0 [verified S32]; Voyage MIT [verified S33] |
| Reranker | None found [unknown] | [unknown] | None found [unknown] | Rerank, priced per search, price not shown [verified S20] | Voyage `rerank-3` 0.05, `rerank-3-lite` 0.02 per 1M [verified S15] |

All prices are USD.

## Spending control

- **OpenAI:** "Reaching a project hard limit returns a `429` error with the `project_spend_limit_exceeded` code." The limit resets with the next monthly cycle. "Spend alerts do not enforce a cap." "Enforcement is not instantaneous, so recorded spend can slightly exceed the configured amount." [verified S4]
- **Anthropic:** you can set custom spend limits for each workspace. When usage reaches a limit you set, requests return HTTP 400 ("You have reached your specified workspace API usage limits"). A spend limit on the default workspace "might not count or stop some usage". Thus, create a separate workspace. [verified S10]
- **Gemini:** project spend caps in AI Studio are "experimental and limited in scope". "You are subject to overages for around a 10 minute latency period." With prepay, all keys stop at a zero balance. The minimum prepay is USD 5. [verified S11]
- **Mistral:** "API access for that Workspace is suspended until the next month begins or an admin increases the limit." [verified S19]

## Terms and data

- **OpenAI:** "Customer ... owns all Output." Customer Content is not used to improve the Services unless the customer agrees [verified S7a]. Abuse logs are kept "for up to 30 days" [verified S6].
- **Anthropic:** the customer "owns its Outputs". "Anthropic may not train models on Customer Content" [verified S7]. API inputs and outputs are deleted "within 30 days" with exceptions [verified S7b].
- **Gemini paid tier:** prompts are not used to improve products. Google logs prompts "for a limited period of time" for abuse detection. "Google won't claim ownership" of content [verified S17].

## Determinism

- `claude-haiku-5-5`: "Omit `temperature`, `top_p`, and `top_k`." [verified S34]. You cannot set temperature 0.
- GPT-6.2 models: omit `temperature` and `top_p` [verified S35]. For `gpt-6-luna` and `gpt-6.1-terra` the docs do not say [unknown]. Seed support: [unknown].
- Result: no candidate gives a documented deterministic mode. Fix the reasoning effort, the prompt and the schema. Measure run-to-run noise (see the last test).

## Model lifecycle

- Anthropic: "Every Claude model ID is a pinned snapshot, including the dateless IDs" [verified S9].
- OpenAI: the `gpt-6-luna` and `gpt-6.1-terra` pages list only one snapshot, the dateless ID [verified S3]. The docs do not say that this ID is frozen [unknown]. A dated `gpt-6-luna-20260922` ID appears on an aggregator [reported S36].
- OpenAI `gpt-5-mini` shuts down on 2026-12-11 and `gpt-4.1` on 2027-01-14 [verified S22]. Do not use them.
- `text-embedding-3-small` has no announced shutdown [verified S22].

## Ragas

Ragas 0.4.4 (2026-11-14), Apache-2.0, Python >=3.9 [verified S37, S38]. `llm_factory` examples use `provider="openai"`, `"anthropic"`, `"google"`, `"mistral"`, `"cohere"` [verified S25]. Embedding classes: `OpenAIEmbeddings`, `GoogleEmbeddings`, `LiteLLMEmbeddings` and others [verified S26].

## Judge choice

- Self-preference: "an LLM evaluator scores its own outputs higher than others'". Self-recognition correlates linearly with this bias [verified S39].
- MT-Bench paper lists "self-enhancement" bias of LLM judges [verified S40].
- Decision: use a judge from a different model family than the answer model.

## Cost estimate

This is an ESTIMATE. Assumptions:

- Corpus 300k tokens, embedded 3 times = 0.9M tokens.
- 55 questions x 8 versions = 440 answer calls. Each: 4k input, 1k output (reasoning included).
- Judge: 440 judge calls plus about 3 Ragas faithfulness calls per answer = 1,760 calls. Each: 4k input, 500 output.
- Claude tokenizer makes "approximately 30% more tokens" [verified S8]. I apply x1.3 to Claude counts. This factor is an assumption.
- Standard prices, no batch, no caching.

| Item | Recommended | Alternative |
|---|---|---|
| Embeddings (`text-embedding-3-small`) | 0.02 | 0.02 |
| Answers | Haiku 5.5: 2.3M in, 0.57M out = 0.52 | luna: 1.76M in, 0.44M out = 0.40 |
| Judge + Ragas | terra: 7.0M in, 0.88M out = 11.40 | Sonnet 5.5: 9.2M in, 1.14M out = 29.70 |
| **Total (USD)** | **about 12** | **about 30** |

Set each monthly cap to about 2x the estimate (for example, USD 25 per provider). The Batch API halves these figures on both providers [verified S1, S8].

## Weak points of the recommended option

1. You cannot set temperature on `claude-haiku-5-5`. Answers can change between runs. The planned baseline parameter `temperature: 0` cannot apply; the config needs `effort` instead.
2. The docs do not say that `gpt-6.1-terra` is frozen. Mitigation: store all raw answers. Log the `model` field of each response. Re-judge both test runs in one session if the judge changes.
3. Two providers mean two keys, two caps, and two sets of terms.
4. Haiku is the smallest current Claude model. Anthropic describes it "for high-volume, latency-sensitive tasks such as classification, extraction, and routing" [verified S9]. A client can say that the baseline used a weak model. Sonnet 5.5 costs 20x more per token, but answers are a small part of the cost: Sonnet 5.5 answers add about USD 10 (2.3M in x 2 + 0.57M out x 10) [estimate].
5. A new Anthropic organisation can start in a low "Evaluation" tier [verified S10].
6. OpenAI cap enforcement has a small overage [verified S4].
7. No reranker on OpenAI or Anthropic. A later reranker adds a third provider (for example, Voyage).

## One test that can show the recommendation is wrong

Run the 15 dev questions 3 times with the same baseline pipeline. Record the judge's "correct" count and the Ragas faithfulness mean for each run. If the spread between runs is equal to or larger than the gain you expect from the fixed pipeline (for example, 2 or more of 15 questions), the recommendation is wrong for this evaluation design. Then use a stronger answer model or more runs per version.

## Sources

All checked 2026-11-27.

- S1 OpenAI pricing: https://developers.openai.com/api/docs/pricing.md
- S2 OpenAI models: https://developers.openai.com/api/docs/models.md
- S3 OpenAI model pages: https://developers.openai.com/api/docs/models/gpt-6-luna.md , https://developers.openai.com/api/docs/models/gpt-6.1-terra.md
- S4 OpenAI spend limits: https://developers.openai.com/api/docs/guides/spend-limits.md
- S5 OpenAI supported countries: https://developers.openai.com/api/docs/supported-countries
- S6 OpenAI your data: https://developers.openai.com/api/docs/guides/your-data
- S7a OpenAI Services Agreement: https://openai.com/policies/services-agreement/
- S7 Anthropic Commercial Terms: https://www.anthropic.com/legal/commercial-terms
- S7b Anthropic API data retention: https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-commercial-api-data
- S8 Anthropic pricing: https://platform.claude.com/docs/en/about-claude/pricing.md
- S9 Anthropic models overview: https://platform.claude.com/docs/en/models/overview.md
- S10 Anthropic rate and spend limits: https://platform.claude.com/docs/en/api/rate-limits.md
- S11 Gemini billing: https://ai.google.dev/gemini-api/docs/billing?hl=en
- S12 Gemini pricing: https://ai.google.dev/gemini-api/docs/pricing
- S13 Gemini models and structured output: https://ai.google.dev/gemini-api/docs/models?hl=en , https://ai.google.dev/gemini-api/docs/structured-output
- S14 Gemini regions: https://aistudio.google.com/docs/available-regions.md
- S15 Voyage pricing: https://docs.voyageai.com/docs/pricing ; Voyage billing (no cap found): https://www.mongodb.com/docs/voyageai/management/billing/
- S16 Claude API regions: https://platform.claude.com/docs/en/api/supported-regions
- S17 Gemini API terms: https://ai.google.dev/gemini-api/terms
- S18 Mistral pricing: https://docs.mistral.ai/inference/pricing
- S19 Mistral limits: https://docs.mistral.ai/admin/workspaces/usage-limits.md ; training opt-out: https://help.mistral.ai/en/articles/455207
- S20 Cohere pricing: https://cohere.com/pricing , https://docs.cohere.com/docs/how-does-cohere-pricing-work
- S21 Claude structured outputs: https://platform.claude.com/docs/en/build-with-claude/structured-outputs.md
- S22 OpenAI deprecations: https://developers.openai.com/api/docs/deprecations.md
- S23 Gemini deprecations: https://ai.google.dev/gemini-api/docs/deprecations
- S24 Claude deprecations: https://platform.claude.com/docs/en/about-claude/model-deprecations
- S25 Ragas LLM adapters: https://docs.ragas.io/en/stable/howtos/llm-adapters/
- S26 Ragas embeddings: https://docs.ragas.io/en/stable/references/embeddings/
- S27 Ragas Gemini: https://docs.ragas.io/en/stable/howtos/integrations/gemini/
- S28 https://github.com/openai/openai-python
- S29 https://github.com/googleapis/python-genai
- S30 https://github.com/mistralai/client-python
- S31 https://github.com/cohere-ai/cohere-python
- S32 https://github.com/anthropics/anthropic-sdk-python
- S33 https://github.com/voyage-ai/voyageai-python
- S34 Claude Haiku 5.5: https://platform.claude.com/docs/en/models/haiku-5-5/overview
- S35 OpenAI latest-model guide: https://developers.openai.com/api/docs/guides/latest-model.md
- S36 [reported] OpenRouter: https://openrouter.ai/openai/gpt-6-luna-20260922:batch
- S37 Ragas repo: https://github.com/explodinggradients/Ragas
- S38 Ragas on PyPI: https://pypi.org/project/ragas/
- S39 Panickssery, Bowman, Feng (2024), arXiv:2404.13076: https://arxiv.org/abs/2404.13076
- S40 Zheng et al. (2023), arXiv:2306.05685: https://arxiv.org/abs/2306.05685
