# Region-aware RAG: an HR-policy assistant that gives the right region's rule, cites it, and says when it doesn't know

A document assistant over UK employment guidance, built two times: first a realistic baseline, then a fixed version. This page gives the measured difference between the two on questions that were frozen before any tuning. All failures are included.

**Video (3 minutes):** {video}

The source code is private. This page gives the results, the method and every failed answer.

## The problem

Great Britain and Northern Ireland have different employment law. The redundancy pay cap, the right to ask for flexible working and paternity leave all differ. A company that puts a chatbot on its HR policies has the same problem when its rules differ by country, region or team. A typical first build fails in two ways:

- It gives the rule of the **wrong region**, because the other region's page is about the same topic and uses the same words.
- It **answers questions that the documents don't cover**, with general advice that is in none of its sources.

## The result

40 new test questions (`test-v2`), written and frozen before the fixed version was tuned. One run of each version. Labels by an LLM judge.

| | Baseline | Fixed version (`fixed-v2`) |
| --- | --- | --- |
| Wrong-region answers (10 trap questions) | 4 of 10 | **0 of 10** |
| Questions the documents don't cover, refused (7) | 0 of 7 | **7 of 7** |
| Answerable questions refused by mistake (33) | 0 of 33 | **0 of 33** |
| Answers with a link to their source (33) | 0 of 33 | **33 of 33** |
| Citations that support their claim | none | 180 of 211 |
| Correctness (judge; 1 correct, 0.5 partial, 0 wrong) | 0.712 | 0.758 |
| Correctness after a hand check of the failures | — | 0.864 |
| Faithfulness to the sources (Ragas) | 0.700 | 0.784 |
| Time to the first words, median | 4.1 s | 1.5 s |
| Time to the full answer, 95th percentile | 10.1 s | 4.1 s |
| Cost for each question | USD 0.0009 | USD 0.0077 |

- The fixed version never gave the other region's rule, refused every question the documents don't cover, and refused no question they do cover.
- The hand check found 3 answers that the judge marked wrong but that are correct: each adds a true detail from its cited source. [`docs/judge-check.md`](docs/judge-check.md) gives each one.
- An earlier fixed version (`fixed`) is about 10 times cheaper and slower (full answer, 95th percentile: 9.3 s). Both are in [`results/summary-test-v2-fixed.md`](results/summary-test-v2-fixed.md).

### One failure that remains

A worker earns £900 a week and asks about redundancy pay after 10 years. The fixed version's answer first says the total is **£9,000**. The next sentences apply the weekly cap of £751 and give the correct **£7,510**. The answer model has no thinking step, so it can write a total before it calculates it. This and each other failed answer, with its cause, is in [`results/failures-test-v2.md`](results/failures-test-v2.md) and [`docs/limits.md`](docs/limits.md).

## What was built

[`docs/architecture.md`](docs/architecture.md) has the diagram, each step of the fixed version, and the same steps in LangChain and common vector stores.

In short, the fixed version:

1. splits each page at its headings, and puts the region and the page title on each part;
2. finds the asker's region (from the app, or from a town in the question) and searches only that region's pages;
3. combines keyword search and vector search;
4. answers only from numbered sources, with a link on each claim, or says exactly: "This isn't covered by these documents."

Each step was added one at a time and measured on development questions only.

## How it was evaluated

[`docs/evaluation.md`](docs/evaluation.md) gives the method. In short:

- Each question has a gold answer and a gold source. Four kinds: one page, two or more pages, trap (the rule differs between the regions), and not covered by the documents.
- The test questions were committed and their hash recorded before any version ran on them. Each version ran on them exactly one time.
- An LLM judge from a different model family scored each answer against the gold answer. Its labels were checked by hand.

## All results

| Test set | Summary | Each question | Each failed answer |
| --- | --- | --- | --- |
| `test-v2` (40 questions; baseline, `fixed`, `fixed-v2`) | [summary](results/summary-test-v2.md) | [40 rows](results/test-v2.md) | [failures of `fixed-v2`](results/failures-test-v2.md) |
| `test` (40 questions; baseline, `fixed`) | [summary](results/summary-test.md) | [40 rows](results/test.md) | [failures of `fixed`](results/failures-test.md) |

The questions and their gold answers are in [`questions/`](questions/).

## Limits

[`docs/limits.md`](docs/limits.md) gives each limit. The most important: each test set has 40 questions, so one answer moves a rate by several points; the team wrote the questions; the judge is an LLM, checked by one person; a gain on the development questions did not fully hold on new questions.

## Data

Public guidance from [GOV.UK](https://www.gov.uk/) (Great Britain, 20 pages) and [nidirect](https://www.nidirect.gov.uk/) (Northern Ireland, 24 pages), fetched on 2026-11-29. The guidance stands in for a company's own policies.

Contains public sector information licensed under the Open Government Licence v3.0. See [ATTRIBUTION.md](ATTRIBUTION.md). This project is not endorsed by GOV.UK, nidirect or any government body. It is a demo, not legal advice.
