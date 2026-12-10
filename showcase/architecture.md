# Architecture

Two versions answer the same questions from the same documents. The baseline is a realistic first build. The fixed version (`fixed-v2`) adds one change at a time. Each change was measured on the development questions only, never on the test questions ([`ablation.md`](ablation.md)).

```mermaid
flowchart LR
  P["GOV.UK (GB) and nidirect (NI)<br/>employment guidance<br/>44 pages, frozen snapshot"]

  subgraph Base["Baseline: a realistic first build"]
    B1["Chunks of about 1,000 tokens"] --> B2["Vector search, top 4"]
    B2 --> B3["Claude Haiku 5.5<br/>prompt: answer the question"]
  end

  subgraph Fix["Fixed version (fixed-v2)"]
    F1["One chunk for each section<br/>header: region + page title"]
    Q["Question + asker region<br/>or a town named in the question"] --> F2["Region filter:<br/>only the asker's region"]
    F1 --> F2
    F2 --> F3["Keyword search top 20<br/>+ vector search top 20<br/>fused, top 8"]
    F3 --> F4["Claude Sonnet 5.5, no thinking step<br/>numbered sources only"]
    F4 --> F5{"Do the sources<br/>answer it?"}
    F5 -- yes --> F6["Answer with a link<br/>on each claim"]
    F5 -- no --> F7["This isn't covered<br/>by these documents."]
  end

  P --> B1
  P --> F1

  subgraph Eval["Evaluation"]
    E1["Frozen test questions<br/>with gold answers"] --> E2["One run of each version<br/>answers, cost, time saved"]
    E2 --> E3["LLM judge, checked by hand<br/>Ragas faithfulness<br/>retrieval hit, region, refusal"]
    E3 --> E4["Before-and-after tables<br/>failures included"]
  end

  B3 --> E2
  F6 --> E2
  F7 --> E2
```

## The steps of the fixed version

| Step | What it does | Why |
| --- | --- | --- |
| Section chunks with a header | Each page is cut at its headings (about 500 tokens or fewer). Each part starts with its region, page title and heading, for example `[GB] Holiday entitlement › Calculating leave`. | Each passage carries its region, which the region filter needs, and the model sees where each passage comes from. |
| Region filter | The asker's region comes from the app, or from a place named in the question. The search uses only the pages of that region. | On the development trap questions, the sources from the other region fell from 1 for each question to 0. |
| Hybrid search | Keyword search (BM25) and vector search, 20 results each, fused by reciprocal rank fusion (k = 60); the top 8 go to the model. | On the development questions, wrong answers fell from 3 to 1 at the same cost. |
| Search lines | For each chunk, a model wrote one line of questions that the chunk answers, one time. Only the keyword search reads these lines; the answer model never sees them. | Workers ask "before my next shift"; the guidance says "daily rest". |
| Grounded answer | The model gets numbered sources and must put a source number on each claim, keep each condition of a rule, state the region, and answer "This isn't covered by these documents." when the sources don't answer. | The baseline answered every question, with no links. |
| No thinking step | The answer model writes at once. | The first words come after about 1.5 s instead of about 5 s. The cost: a total can be written before it is calculated (see the [failures](../results/failures-test-v2.md)). |

Tried and **not** kept: a reranker model (one more correct development answer for 2.6 times the cost and 2 times the time, and the passages it kept changed between runs) and less thinking on the earlier answer model (a reply error and a small time gain).

## The same steps in common tools

The demo uses small parts (numpy, SQLite FTS5, the provider SDKs) so that each step is easy to measure. Each step has a usual part in LangChain and in the common vector stores:

| Step | This demo | LangChain | Vector store |
| --- | --- | --- | --- |
| Section chunks with a header | a section chunker | `MarkdownHeaderTextSplitter`, then a size splitter | any |
| Region filter | a filter on the `region` field of each chunk | a metadata filter in the retriever `search_kwargs` | pgvector, Pinecone and Qdrant metadata filters |
| Hybrid search | SQLite FTS5 BM25 and numpy vectors, reciprocal rank fusion | `EnsembleRetriever` with `BM25Retriever` and a vector retriever | PostgreSQL full-text search beside pgvector; Pinecone and Qdrant sparse vectors |
| Grounded answer | a prompt and the structured output of the API | a chat prompt template and `with_structured_output` | any |
| Vector store | exact cosine search over a few hundred chunks | a `VectorStore` retriever | pgvector, Pinecone or Qdrant for a larger corpus |

## Models

| Use | Model |
| --- | --- |
| Embeddings | OpenAI `text-embedding-3-small` |
| Answers, baseline | Anthropic Claude Haiku 5.5 |
| Answers, fixed version | Anthropic Claude Sonnet 5.5, no thinking step |
| Search lines (written once) | Anthropic Claude Haiku 5.5 |
| Judge and Ragas faithfulness | OpenAI `gpt-6-luna` (a different model family from the answers) |

All models are used through their APIs. Each call is logged with its tokens, cost and time.
