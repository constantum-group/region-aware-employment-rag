# Region-aware employment RAG

A document assistant over UK employment guidance, built two times: a realistic baseline first, then a fixed version. The result is the measured difference between them on a frozen set of test questions.

The documents are public guidance from two regions with different employment law: Great Britain (GOV.UK) and Northern Ireland (nidirect). A question from a worker in one region must get the rule of that region, with links to the passages that support the answer. When the documents do not answer a question, the assistant must say so.

**Status:** in development. The corpus is frozen (`corpus-v1`). The questions, the pipeline and the results come next. No result is published yet.

## Corpus (`corpus-v1`)

The pages were fetched on 2026-11-29. `data/topics.csv` lists the topics and their pages. `data/processed/` has one JSON file for each page, split into sections. `data/manifest.csv` lists each page with its word count and the hashes of its raw and processed files.

| Region | Source | Pages | Sections | Words |
|---|---|---:|---:|---:|
| GB (England, Wales and Scotland) | [GOV.UK](https://www.gov.uk/) | 20 | 336 | 23,174 |
| NI (Northern Ireland) | [nidirect](https://www.nidirect.gov.uk/) | 24 | 266 | 23,395 |
| Total | | 44 | 602 | 46,569 |

Words per topic (a page counts in each topic that lists it). The rules differ between the two regions in 11 of the 20 topics:

| Topic | GB words | NI words | Rules differ between GB and NI |
|---|---:|---:|---|
| holiday entitlement | 2,296 | 852 | no |
| bank holidays | 737 | 270 | yes |
| sick pay | 690 | 1,178 | no |
| maternity leave | 1,016 | 747 | no |
| paternity leave | 1,698 | 980 | yes |
| parental leave | 533 | 692 | yes |
| parental bereavement leave | 1,627 | 2,587 | yes |
| carer's leave | 570 | 622 | yes |
| time off for dependants | 591 | 1,258 | no |
| flexible working | 1,101 | 1,895 | yes |
| rest breaks | 965 | 1,052 | no |
| notice periods | 518 | 982 | no |
| redundancy | 2,118 | 2,577 | yes |
| unfair dismissal | 1,119 | 837 | yes |
| minimum wage | 459 | 1,903 | no |
| discrimination at work | 662 | 1,294 | yes |
| tribunal claims | 2,766 | 437 | yes |
| sunday working | 325 | 688 | yes |
| working time limits | 753 | 977 | no |
| shared parental leave | 2,630 | 1,567 | no |

The corpus files of `corpus-v1` do not change. `make ingest` (fetch, parse, manifest) fetches the pages as they are on that day and writes new corpus files over the files of `corpus-v1`. Use it only to make a new corpus version. The raw pages of `corpus-v1` are not in this repository.

## Development

Requirements: [uv](https://docs.astral.sh/uv/) 0.13.9 or newer.

```bash
uv sync --locked                                # install the locked dependencies
uv run --locked python tools/check.py unit     # lint, format check and unit tests
```

`ARCHITECTURE.md` gives the module contracts and the data formats. `DECISIONS.md` gives the technical decisions. `TESTS.md` lists the tests.

## Attribution

Contains public sector information licensed under the Open Government Licence v3.0.

The sources, the licence and the changes that we made to the text are in [ATTRIBUTION.md](ATTRIBUTION.md). This project is not endorsed by GOV.UK, nidirect or any government body.
