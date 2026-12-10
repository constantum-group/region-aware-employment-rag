# Architecture

Two versions answer the same questions from the same documents. The baseline is a realistic first build. The fixed version (`fixed-v2`) adds one change at a time. Each change was measured on the development questions only, never on the test questions ([`eval/ablation.md`](../eval/ablation.md)). The diagram is in the [README](../README.md#what-was-built). The module contracts and the data formats are in [`ARCHITECTURE.md`](../ARCHITECTURE.md).

## The steps of the fixed version

| Step | What it does | Why |
| --- | --- | --- |
| Section chunks with a header | Each page is cut at its headings (about 500 tokens or fewer). Each part starts with its region, page title and heading, for example `[GB] Holiday entitlement › Calculating leave`. | Each passage carries its region, which the region filter needs, and the model sees where each passage comes from. |
| Region filter | The asker's region comes from the app, or from a place named in the question. The search uses only the pages of that region. | On the development trap questions, the sources from the other region fell from 1 for each question to 0. |
| Hybrid search | Keyword search (BM25) and vector search, 20 results each, fused by reciprocal rank fusion (k = 60); the top 8 go to the model. | On the development questions, wrong answers fell from 3 to 1 at the same cost. |
| Search lines | For each chunk, a model wrote one line of questions that the chunk answers, one time. Only the keyword search reads these lines; the answer model never sees them. | Workers ask "before my next shift"; the guidance says "daily rest". |
| Grounded answer | The model gets numbered sources and must put a source number on each claim, keep each condition of a rule, state the region, and answer "This isn't covered by these documents." when the sources don't answer. | The baseline answered every question, with no links. |
| No thinking step | The answer model writes at once. | The first words come after about 1.5 s instead of about 5 s. The cost: a total can be written before it is calculated (see [`docs/limits.md`](limits.md) §4). |

Tried and **not** kept: a reranker model (one more correct development answer for 2.6 times the cost and 2 times the time, and the passages it kept changed between runs) and less thinking on the earlier answer model (a reply error and a small time gain).

## How the fixed version was found

Each version is the version before it plus one change. `fixed` (tag `fixed-v1`) is the first fixed version; `fixed-v2` is the version that the demo shows. [`eval/ablation.md`](../eval/ablation.md) gives the development results of each version and the reason for each choice.

| Version | Adds to the version before it | Kept |
| --- | --- | --- |
| `baseline` | Chunks of about 1,000 tokens, vector search top 4, the prompt "answer the question" | — |
| `fix1` | Section chunks (500 tokens or fewer), each with the region and the page title | yes |
| `fix2` | Region filter: the region of the asker, else the region named in the question | yes |
| `fix3a` | Hybrid search: keyword search (BM25) and vector search, reciprocal rank fusion | yes |
| `fix3b` | A reranker model sorts the fused top 20 and keeps the top 4 | no |
| `fix4` | Grounded prompt: numbered sources, a citation for each claim, the exact refusal sentence | yes |
| `fix5`, `fix5-top8` | The grounded prompt also keeps each condition of a rule; the top 8 chunks; no reranker | yes |
| `fix6` | Less model thinking | no |
| `fix7` = `fixed` | A prompt rule for complete answers | yes |
| `fix9a` | Claude Haiku 5.5 with no thinking, for faster first words | no |
| `fix9b` | Claude Sonnet 5.5 with no thinking | yes |
| `fix10` = `fixed-v2` | A search line for each chunk in the keyword search | yes |

## The same steps in common tools

The demo uses small parts (numpy, SQLite FTS5, the provider SDKs) so that each step is easy to read and to measure. Each step has a usual part in LangChain and in the common vector stores:

| Step | This demo | LangChain | Vector store |
| --- | --- | --- | --- |
| Section chunks with a header | `SectionChunker` (`src/ragdemo/index/chunk.py`) | `MarkdownHeaderTextSplitter`, then a size splitter | any |
| Region filter | a filter on the `region` field of each chunk | a metadata filter in the retriever `search_kwargs` | pgvector, Pinecone and Qdrant metadata filters |
| Hybrid search | SQLite FTS5 BM25 and numpy vectors, reciprocal rank fusion | `EnsembleRetriever` with `BM25Retriever` and a vector retriever | PostgreSQL full-text search beside pgvector; Pinecone and Qdrant sparse vectors |
| Reranker (not kept) | one `claude-haiku-5-5` call that ranks the 20 passages | `ContextualCompressionRetriever` with `LLMListwiseRerank` | any |
| Grounded answer | `prompts/grounded-v4.txt` and the structured output of the API | a chat prompt template and `with_structured_output` | any |
| Vector store | exact cosine search over a few hundred chunks | a `VectorStore` retriever | pgvector, Pinecone or Qdrant for a larger corpus |

## Models

| Use | Model |
| --- | --- |
| Embeddings | OpenAI `text-embedding-3-small` |
| Answers, baseline and `fixed` | Anthropic Claude Haiku 5.5 |
| Answers, `fixed-v2` | Anthropic Claude Sonnet 5.5, no thinking step |
| Search lines (written one time) | Anthropic Claude Haiku 5.5 |
| Judge and Ragas faithfulness | OpenAI `gpt-6-luna` (a different model family from the answers) |

All models are used through their APIs. Each call is logged with its tokens, cost and time (`make costs`).
