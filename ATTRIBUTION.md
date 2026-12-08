# Attribution

Contains public sector information licensed under the Open Government Licence v3.0.

Licence: [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) (SPDX: `OGL-UK-3.0`).

## Sources

| Site | Region | Pages | Snapshot |
|---|---|---|---|
| [GOV.UK](https://www.gov.uk/) | GB (England, Wales and Scotland) | 20 | 2026-11-29 |
| [nidirect](https://www.nidirect.gov.uk/) | NI (Northern Ireland) | 24 | 2026-11-29 |

The list of pages is in `data/topics.csv`. The processed text is in `data/processed/`. `data/manifest.csv` gives each page with its URL, the time of its fetch (`fetched_at`, UTC) and the hashes of its files. The snapshot is the git tag `corpus-v1`.

## What we changed
- We kept only the main text of each page. We removed navigation, footers, forms, related links, images and contact boxes.
- We split the text into sections at the headings. GB bank holidays are lines of dates from the GOV.UK calendar data.
- We did not change the words of the guidance text. The GB bank holiday sections are the exception: their lines (date and name of each holiday) are made from the GOV.UK calendar data.
- `data/context/` has one line of search questions for each part of the text, written by a model (Claude Haiku 5.5) from that part. The search uses these lines to find a part; they are not guidance text, and the answers do not use them.

## What is not included
- No logos, crests, images or other third-party material.
- This project is not endorsed by GOV.UK, nidirect or any government body. The pages can change after the snapshot date. For current guidance, use the source sites.
