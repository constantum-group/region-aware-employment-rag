# DECISIONS

Two levels. *Hard to reverse:* options, weak points, a test that can show the choice is wrong, the owner's reason, status, date. *Easy to reverse:* one line. Do not delete entries. A new fact opens a decision again with a new entry.

IDs: "D-new-<feature>-NN". The ID is permanent; there is no renumbering (owner, 2026-12-02). The status line shows PROPOSED or ACCEPTED and the date.

## Starting points (from the project brief, 2026-11-26)

| ID | Decision | Status |
|---|---|---|
| D-new-setup-01 | Corpus: GOV.UK (GB) and nidirect (NI) employment guidance, Open Government Licence v3.0. | ACCEPTED 2026-11-26 |
| D-new-setup-02 | Models: embeddings, answers, and judging through an external API only. No local language model. | ACCEPTED 2026-11-26 |
| D-new-setup-03 | No public live endpoint. The public output is the repository, the README, and a video. | ACCEPTED 2026-11-26 |

## Hard to reverse

### D-new-setup-04: Python package manager — uv
- Status: ACCEPTED 2026-11-27 (owner choice in the setup chat).
- Options: uv (`uv.lock`); pip + pip-tools (`requirements.txt`); Poetry (`poetry.lock`).
- Weak points of uv: a younger tool than pip; each contributor and CI must install it.
- Test that can show it is wrong: `uv sync --locked` fails on a fresh clone on a contributor laptop or in CI.
- Reason (owner): ______

### D-new-setup-05: Process files — split between public and private
- Status: ACCEPTED 2026-11-27 (owner choice in the setup chat).
- Public (this repository): `CLAUDE.md`, `AGENTS.md`, `PLAN.md`, `DECISIONS.md`, `ARCHITECTURE.md`, `TESTS.md`. Roles only, no names.
- Private (company records): `RULES.md`, `CONTRIBUTING.md`, `STATE.md`, handovers. `.gitignore` lists `RULES.md` and `STATE.md`, so that a local copy cannot go into git.
- Options: all public; all private; split.
- Weak point of the split: `CLAUDE.md` imports `RULES.md`, which is not in a fresh clone. An agent without the private copy has only the short rules.
- Test that can show it is wrong: a new contributor's agent starts with no `RULES.md` and does not stop.
- Reason (owner): ______

### D-new-setup-06: API provider and models (embedding, answer, judge)
- Status: ACCEPTED 2026-11-27 (owner, setup chat). Research: `docs/research/api-provider.md`.
- Decision: embeddings `text-embedding-3-small` (OpenAI); answers `claude-haiku-5-5` (Anthropic); judge and Ragas LLM `gpt-6-luna` (OpenAI). One OpenAI project and one non-default Anthropic workspace, each with a hard monthly limit of USD 10. One key for each contributor. No Batch API (the latency metric needs synchronous calls).
- Options: F (Gemini free tier, about USD 1); E (this decision, about USD 2); A (Sonnet 5.5 answers, `gpt-6.1-terra` judge, about USD 22); OpenAI only.
- Weak points: both chat models are the smallest tier of their provider; the docs do not say that `gpt-6-luna` is frozen; two providers mean two keys and two caps.
- Test that can show it is wrong: the judge agrees with the owner's labels on fewer than 8 of 10 dev answers. Then the judge moves to `gpt-6.1-terra`.
- Reason (owner): the cheapest option that keeps a pinned answer model, a judge from a different model family, and a hard cap on each key.

### D-new-setup-10: Fixed effort values instead of temperature 0
- Status: ACCEPTED 2026-11-27 (owner, setup chat).
- Fact: Claude Haiku 5.5 docs say "Omit `temperature`, `top_p`, and `top_k`" [verified, platform.claude.com, 2026-11-27]. No candidate documents a deterministic mode.
- Decision: no `temperature` key. Each config has fixed `answer_effort` and `judge_effort` (`medium`, the provider default) and fixed `answer_max_tokens` (4096) and `judge_max_tokens` (2048). An answer that stops at the token limit is an error, not a result. The baseline runs 3 times on the dev set; the report gives the spread.
- Options: (a) this decision; (b) temperature only where a model accepts it, with no noise measurement.
- Weak point: answers can change between runs, so one run per version on the test set has noise.
- Test that can show it is wrong: the spread of the 3 dev runs is 2 or more of 15 questions. Then each version needs more runs.

### D-new-setup-07: Code licence for our own code (MIT or Apache-2.0)
- Status: OPEN. `main` has no `LICENSE` file yet.

### D-new-ci-01: Where CI runs — the company `check` command, with uv from `pipx run`
- Status: REPLACED 2026-11-28 by D-new-ci-08 (owner). It was merged with pull request #2 while it was PROPOSED. It breaks `RULES.md` §0: pipx gets uv, and the check needs `make` and bash.
- Facts:
  - The company workflow runs on `ubuntu-latest`, runs `bash -c "<check>"`, and installs no Python tools [verified, `constantum-group/claude-files` `.github/workflows/company-check.yml`, 2026-11-27].
  - The Ubuntu 24.04 runner has `make` 4.3, `pipx` 1.16.7 and Python 3.12.3, and has no uv [verified, `actions/runner-images` `images/ubuntu/Ubuntu2404-Readme.md`, image 20261122.23.1, 2026-11-27].
- Decision: `check` in `.claude/claude-files.json` is `export UV="pipx run --spec uv==0.13.9 uv" && make install && bash check.sh unit`. The `Makefile` calls `$(UV)` (default `uv`, `?=` reads the environment), so the same targets run locally and in CI. uv 0.13.9 is the version that wrote `uv.lock` (lock `revision = 5`) [run, 2026-11-27].
- Options:
  - (a) This decision: no new workflow file.
  - (b) A new `.github/workflows/ci.yml` with `astral-sh/setup-uv`. It does not remove the problem: `check` must be set, and the company job runs it without uv.
  - (c) Ask for a uv step in the company workflow. That changes a company file for one project.
- Weak points: the `check` text is long. The CI uv version is pinned in `check`, and each contributor installs uv on their own. A uv older than 0.13.9 can possibly not read lock `revision = 5` [unknown]. The company build-check hook also runs `check` on each contributor laptop, so the laptop needs `make` and `pipx` on PATH.
- Test that can show it is wrong: L-ci-01. The `check` workflow is not green on the pull request.
- Reason (owner): ______

### D-new-ci-02: Secret scan — gitleaks in pre-commit and in the company CI
- Status: ACCEPTED 2026-11-29 (owner). The hook is on `main` since pull request #2 (`ci/lint-tests-ci`).
- Facts:
  - The company workflow already runs gitleaks 8.21.2 on the full history at each push [verified, `company-check.yml`, 2026-11-27].
  - gitleaks is MIT [reported, GitHub repository metadata, 2026-11-27]. The pre-commit hook `gitleaks` at `v8.21.2` runs `gitleaks protect --staged` [verified, `.pre-commit-hooks.yaml` at `v8.21.2`, 2026-11-27]. The hook does not use the gitleaks GitHub Action, so the Action licence key question does not apply.
- Decision: the pre-commit hook `gitleaks` at `v8.21.2` (the same version as the company CI) blocks a commit with a secret. The company CI scans the history. The owner turns on GitHub secret scanning and push protection in the repository settings (brief rule 6).
- Options: (a) this decision; (b) GitHub secret scanning and push protection only (no local block before the commit).
- Weak points: the hook is `language: golang`, so pre-commit downloads a Go toolchain into its cache at the first commit. A contributor can skip the hook with `--no-verify`. The CI scan and push protection stay as the second and third checks.
- Test that can show it is wrong: L-ci-02. The fake key commit is made.
- Reason (owner): L-ci-02 passed (2026-11-27): the hook stopped a fake key before the commit. The CI scan and push protection stay as the second and third checks.

### D-new-ci-08: One check command for every machine — `tools/check.py` run by uv; CI gets uv from the company workflow
- Status: ACCEPTED 2026-11-28 (owner). Replaces D-new-ci-01.
- Facts:
  - The company workflow runs `check` with `bash -c` on `ubuntu-latest` [verified, `constantum-group/claude-files` `.github/workflows/company-check.yml`, 2026-11-28].
  - The company build-check hook runs `check` with Node `spawnSync(…, { shell: true })` on each laptop: `cmd.exe` on Windows, `sh` on macOS and Linux [verified, `claude-files` `hooks/build-check.mjs`, 2026-11-28].
  - The Ubuntu 24.04 runner has no uv [verified, `actions/runner-images` `images/ubuntu/Ubuntu2404-Readme.md`, image 20260823.283.1, 2026-11-28].
  - uv supports macOS, Linux and Windows, and `uv run` runs a command in the project environment [verified, docs.astral.sh/uv, 2026-11-28].
  - `astral-sh/setup-uv` (MIT) installs uv in GitHub Actions. With no version input, it reads `required-version` from `uv.toml` or `pyproject.toml` [verified, github.com/astral-sh/setup-uv README, v10.3.2, 2026-11-28].
  - The organisation allows only actions that `constantum-group` owns or that GitHub made. The run of pull request #3 stopped with "The action astral-sh/setup-uv@v10.3.2 is not allowed" [run, GitHub Actions run 46137588162, 2026-11-28].
  - The official uv installer installs a pinned version from a versioned URL (`https://astral.sh/uv/<version>/install.sh`). `UV_NO_MODIFY_PATH=1` stops it from changing shell profiles [verified, docs.astral.sh/uv/getting-started/installation, 2026-11-28].
- Decision:
  - `check` in `.claude/claude-files.json` is `uv run --locked python tools/check.py unit`. It has no shell syntax, so the same text runs in bash, sh and `cmd.exe`. `uv run --locked` also syncs the environment, so `make install` is not needed.
  - `tools/check.py` replaces `check.sh`: plain Python, the same on each OS.
  - The company workflow installs uv when the repository has a `uv.lock` (see D-new-ci-11 for how).
  - `pyproject.toml` sets `[tool.uv] required-version = ">=0.13.9"`, the version that wrote `uv.lock`.
- Options:
  - (a) This decision.
  - (b) A project workflow `.github/workflows/ci.yml` with `setup-uv`, and no company change. The company job runs `check` with no uv, so it stays red next to a green project CI.
  - (c) Install uv inside `check`. The install command differs between bash and `cmd.exe`, and it is a hidden install (`RULES.md` §7).
  - (d) D-new-ci-01: pipx gets uv. It breaks `RULES.md` §0, and it needs `make` and bash on each laptop.
- Weak points: the fix depends on a company file. Each laptop must install uv 0.13.9 or newer by itself. `check.py` shows the output of a step only when the step ends.
- Test that can show it is wrong: L-ci-01 (the company check is not green on the pull request) or L-ci-03 (the company hook fails in `cmd.exe` on a Windows laptop).
- Reason (owner): one check command that works the same in CI and on each laptop, with uv as the only Python tool (`RULES.md` §0). The CI machine gets uv from the company workflow, not from a workaround in this repository.

### D-new-topics-03: Topic shortlist — 20 topics after the first go/no-go count
- Status: ACCEPTED 2026-11-29 (owner).
- Facts: the first 15 topics gave 8 that differ between GB and NI and 7 that are the same [verified, the GOV.UK and nidirect pages of each topic, 2026-11-29]. The go/no-go rule (`PLAN.md` §6) needs 10 or more.
- Decision: add 5 topics: 3 that differ (discrimination at work, tribunal claims, Sunday working) and 2 that are the same (working time limits, shared parental leave). Claude read the two pages of each new topic before it gave the topic a label. Result: 11 of 20 differ. GO.
- Options: (a) this decision; (b) a second licence-checked source; (c) a lower threshold in `PLAN.md` §6.
- Weak points: we searched for the 3 new differing topics after the first count. Thus the topic set is not a random sample. The README must say: 8 of the first 15 topics differ, then 5 topics were added.
- Test that can show it is wrong: the question set cannot get 10 or more trap questions with a clear GB/NI difference from these pages.
- Reason (owner): the gate checks that there are enough real GB/NI differences for trap questions. A topic that we searched for is still a real difference. The 2 same topics keep control questions in the mix.

### D-new-fetcher-01: Raw pages are not in git
- Status: ACCEPTED 2026-11-29 (owner, chat of RAG 2.3).
- Decision: `data/raw/` is git-ignored. At `corpus-v1`, git gets `data/processed/` and `data/manifest.csv`, with the `sha256` of each raw file. A private archive outside the public repository keeps the raw files of `corpus-v1` (where: decide at `corpus-v1`).
- Options: (a) commit all of `data/raw/`; (b) this decision; (c) commit only the GOV.UK JSON.
- Weak points: a person outside the team cannot parse the exact raw bytes again. If the private archive is lost, a parser fix after `corpus-v1` needs a new fetch, and the pages can be different.
- Test that can show it is wrong: the README or the acceptance check (RAG 10.1) must show a parse from the source files of `corpus-v1`. Then (a) is necessary.
- Reason (owner): raw pages give no value to a client, and they put site-wide text (contact details, forms, scripts) into the public history for ever (brief rule 6). The `sha256` in the manifest still shows which bytes were parsed.

### D-new-fetcher-02: GB bank holidays come from `bank-holidays.json`
- Status: ACCEPTED 2026-11-29 (owner, chat of RAG 2.3).
- Facts: `https://www.gov.uk/api/content/bank-holidays` has `schema_name` `calendar` and an empty `details`: no body and no parts [verified, gov.uk, 2026-11-29]. `https://www.gov.uk/bank-holidays.json` has the divisions `england-and-wales`, `scotland` and `northern-ireland`, each with a list of events (title, date, notes, bunting), and no prose [verified, gov.uk, 2026-11-29].
- Decision: when the Content API gives `schema_name` `calendar`, the fetcher also gets `<url>.json` and saves it as `<slug>.calendar.json`. The parser (RAG 2.4) makes text sections from the dates.
- Options: (a) this decision; (b) the GOV.UK HTML of this one page, with a second GOV.UK parser; (c) remove the GB URL or the topic (10 of 20 topics differ, the exact limit of `PLAN.md` §6).
- Weak points: the gold answer "8 bank holidays a year in England and Wales" comes from a count of dates. The section text is our wording, not the wording of the page.
- Test that can show it is wrong: in RAG 3, a trap question on bank holidays cannot get a correct gold answer and gold source from the parsed calendar sections.
- Reason (owner): the official structured source; the rule depends on the data (`calendar`), not on a list of special pages.

### D-new-fetcher-08: Parental bereavement leave (NI) — only the page for bereavements on or after 6 April 2026
- Status: ACCEPTED 2026-11-29 (owner, chat of RAG 2.3).
- Facts: `https://www.nidirect.gov.uk/articles/parental-bereavement-leave-and-pay` gives HTTP 301 to `…/parental-bereavement-leave-and-pay-bereavements-6-april-2026` [run, fetch run 1, 2026-11-29]. That page is "bereavements before 6 April 2026" and covers a stillbirth after 24 weeks only. The page for bereavements on or after 6 April 2026 also covers a miscarriage before 24 weeks [verified, nidirect.gov.uk, 2026-11-29]. The `difference` value of the topic comes from that page.
- Decision: remove the old URL from `data/topics.csv`. NI keeps only `…/parental-bereavement-leave-and-pay-bereavements-or-after-6-april-2026`. The `difference` value does not change. `topics.csv` now has 44 URLs (20 GB, 24 NI).
- Options: (a) this decision; (b) replace the old URL with the redirect target, so that the corpus has both NI pages.
- Weak points: the rules from before 6 April 2026 can apply to some people today [unknown]. A question about such a bereavement has no source in the corpus.
- Test that can show it is wrong: in RAG 3, a question needs the rules from before 6 April 2026.
- Reason (owner): the corpus is current guidance. A split by date in one region adds a trap that the demo does not measure.

### D-new-fetcher-09: Discrimination at work (NI) — the new URL of the religious belief page
- Status: ACCEPTED 2026-11-29 (owner, chat of RAG 2.3; accepted with the commit of this change).
- Facts: `https://www.nidirect.gov.uk/articles/religion-or-belief-discrimination` gives HTTP 301 to `…/religious-belief-and-political-opinion-discrimination` [run, fetch run 3, 2026-11-29]. The new page, "Religious belief and political opinion discrimination", says that political opinion is protected and names the Fair Employment Tribunal [verified, nidirect.gov.uk, 2026-11-29]. The `difference` value of the topic agrees with it.
- Decision: replace the old URL with the new URL in `data/topics.csv`. The `difference` value does not change. 44 URLs.
- Options: (a) this decision; (b) remove the URL and keep only `…/introduction-discrimination` for NI.
- Weak point: the slug and the citation URL change from the URL read on 2026-11-29 for D-new-topics-03.
- Test that can show it is wrong: the parsed page (RAG 2.4) does not hold the political opinion rule or the Fair Employment Tribunal.
- Reason (owner): the same topic with a new name; it is the source of the NI rule in the `difference` value.

### D-new-parser-02: Section URL — the URL of the guide part
- Status: ACCEPTED 2026-12-01 (owner, chat of RAG 2.4; handover 10, open question 4).
- Facts: a GOV.UK guide has one URL for each part, for example `https://www.gov.uk/paternity-pay-leave/eligibility` shows the part "Eligibility" [verified, gov.uk, 2026-12-01]. The Content API gives each part with `title`, `slug` and `body` [run, `data/raw/GB/paternity-pay-leave.json`, 2026-12-01].
- Decision: each section in the processed JSON has a `url` field. In a guide, it is `<guide URL>/<part slug>`. The first part of a guide and each other page (GB answer, GB calendar, NI) use the page URL.
- Options: (a) this decision; (b) only the page URL (no field in the section); (c) the part URL and the `h2` anchor (`#id`, GOV.UK only).
- Weak points: GOV.UK can also serve the first part at `<guide URL>/<first slug>` [unknown, 2026-12-01]. We use the guide URL, because `data/topics.csv` gives it. A gold source in RAG 3 must use the same URL form. nidirect pages have no anchors, so one NI page has one URL.
- Test that can show it is wrong: in RAG 3, a gold source needs a finer link than the part (a citation to one `h2` on a long page).
- Reason (owner): accepted the proposal of handover 10. A citation that opens the correct part is enough for R-01.

### D-new-parser-03: GB bank holidays — England and Wales, and Scotland as its own section
- Status: ACCEPTED 2026-12-01 (owner, chat of RAG 2.4; handover 10, open question 5).
- Facts: `bank-holidays.calendar.json` has the divisions `england-and-wales` (83 events), `scotland` (94) and `northern-ireland` (103), 2019 to 2028 [run, `data/raw/GB/bank-holidays.calendar.json`, 2026-12-01].
- Decision: the GB page `bank-holidays` has 2 sections: "England and Wales" and "Scotland". The `northern-ireland` division is not parsed. The NI rules come from the nidirect page.
- Options: (a) this decision; (b) England and Wales only; (c) all 3 divisions in the GB page.
- Weak points: a GB question that does not name a nation can retrieve the dates of both GB sections. The answer must then give both. The sections hold all the dates from 2019 to 2028, also past dates.
- Test that can show it is wrong: in RAG 3 or RAG 6, a bank holiday question gets the dates of the wrong nation.
- Reason (owner): accepted the proposal of handover 10. The GB page must not give NI dates as a GB rule; Scotland is part of GB but has different dates.

### D-new-parser-04: GOV.UK contact and address boxes are not in the corpus
- Status: ACCEPTED 2026-12-01 (owner, chat of RAG 2.4, after the code review of pull request #7).
- Facts: 11 `div.contact` and 4 `div.address` boxes in the GB pages hold telephone numbers, email addresses and postal addresses of public bodies [run, count of `class="contact"` and `class="address"` in the bodies of `data/raw/GB/*.json` of 2026-11-29, 2026-12-01]. Outside these boxes, the GB text has no telephone number or email address [run, search for telephone and email patterns in the GB text of L-parse-01, 2026-12-01]. The NI main content has one helpline number, in the text of `your-rights-if-made-redundant` [run, the same search in the NI main content, 2026-12-01]. R-13: "The repository history has no secrets and no contact details."
- Decision: the parser removes the GOV.UK `contact` and `address` boxes. It does not change the text around them.
- Options: (a) this decision; (b) keep the boxes (R-13 is only about the contact details of the team); (c) also remove telephone numbers and email addresses from the text (one NI number).
- Weak points: some sentences lose their end, for example "call the employment tribunal customer contact centre:" with no number. A question about how to contact a body gets no number. Option (a) is not complete for R-13: the NI number stays.
- Test that can show it is wrong: the owner reads R-13 as "contact details of the team only". Then (b) is better for the answers.
- Reason (owner): "parser is built with my decision" (2026-12-01): the boxes stay out of the corpus.

### D-new-parser-11: Gold source form — `<section url>#<anchor>`, with our own anchor
- Status: ACCEPTED 2026-12-01 (owner, chat of RAG 2.5 and RAG 2.6: "do A if possible and B if not").
- Facts: card RAG 3.1 gives a gold source as `url#section`. The GOV.UK pages give an `id` to each `h2` and `h3`: 245 of 245 [run, `data/raw/GB/*.json` of 2026-11-29, 2026-12-01]. The nidirect pages give an `id` to 0 of 262 `h2` and `h3` in the main article [run, `data/raw/NI/*.html` of 2026-11-29, 2026-12-01]. Level-1 sections and calendar sections have no heading element. A heading text can be in a page two times: 2 cases in the NI pages [run, processed files of 2026-12-01].
- Decision: option B, with option A where it is possible. Each section of a processed file has an `anchor` field. The anchor is made from the heading by the rule of the GOV.UK heading ids: lowercase; only `a-z`, `0-9`, spaces and hyphens stay; the spaces at the start and the end are removed; each character before the first letter is removed; a space becomes a hyphen. In one section URL, the second section with the same anchor gets `-1`, the third `-2`. When a heading has an `id` on the page (the GOV.UK `h2` and `h3`), the anchor must be equal to it: so these sections get option A, and the parser checks it at each run. A heading with no anchor, two sections with the same URL and anchor, or an anchor that is not equal to the page `id`, stop the run. A gold source is `<section url>#<anchor>`. It names exactly one section of `corpus-v1`.
- Options: (A) the `id` of the heading in the page (a link goes to the section on the live page); (B) this decision; (C) an object `{"url", "heading"}` with no fragment.
- Why not A: the nidirect pages have no heading ids, and level-1 and calendar sections have no heading element. A needs a second rule for these sections, and RULES.md §7 does not permit a silent fallback.
- Why not C: card RAG 3.1 and the project brief give the form `url#section`, and long heading texts in each question are easy to type wrong.
- Weak points: on the nidirect pages, an anchor is not on the live page, so a link opens the top of the page. A heading with "Notes" two times gives `notes` and `notes-1`; the number is not on the page. A change of a heading changes the anchor; this cannot happen after `corpus-v1`, but a new corpus version needs new gold sources.
- Result of the rule: on the GOV.UK pages of 2026-11-29, the anchor of each `h2` and `h3` is equal to its page `id`: 245 of 245, so these links go to the section [run, L-parse-02, 2026-12-01]. The trim of spaces and the `-1` of a repeated heading are our rule; no page of 2026-11-29 shows what GOV.UK does in these cases [unknown]. The page `id` check stops the run when they differ.
- Test that can show it is wrong: in RAG 9, the app must link each cited passage to the place of the passage on the live page, also for NI. Then the NI links need a different method (for example a text fragment link).
- Reason (owner): "do A on Q2 if possible and B if not" (2026-12-01). A is not possible for all sections (facts above), so B.

### D-new-corpus-01: Manifest hashes — `raw_sha256` and `processed_sha256`
- Status: ACCEPTED 2026-12-02 (the owner gave this decision to the agent in a written one-time exception, 2026-12-01)).
- Facts: card RAG 2.6 asks for the "sha256 of processed file". D-new-fetcher-01 (ACCEPTED) says that the manifest holds the `sha256` of the raw bytes. One page (GB `bank-holidays`) has 2 raw files; each `.meta.json` file holds the `sha256` of each raw file of its page [run, `data/raw/*/*.meta.json` of 2026-11-29, 2026-12-02].
- Decision: `data/manifest.csv` has two hash columns. `raw_sha256` is the `sha256` of the bytes of `<slug>.meta.json`, so one value fixes all raw bytes of the page. `processed_sha256` is the `sha256` of the processed file. Columns: `slug, url, region, title, words, fetched_at, raw_sha256, processed_sha256` (ARCHITECTURE.md §2.6, §3).
- Options: (a) this decision; (b) `processed_sha256` only, as the card says (D-new-fetcher-01 would need a new decision); (c) `raw_sha256` only (nobody can check the public files against the manifest).
- Weak points: a person outside the team cannot check `raw_sha256`, because the raw pages are private (D-new-corpus-02). The `.meta.json` file also holds `attempts`, which is not page content, so a new fetch of the same bytes gives a different `raw_sha256`.
- Test that can show it is wrong: RAG 10.1 must show a new parse from the source files of `corpus-v1`. Then the raw archive must be public or shared, and a hash of each raw file can be better.
- Reason (owner): see Status. The agent chose (a) because it keeps D-new-fetcher-01 and the card both true.

### D-new-corpus-02: Private archive of the raw pages of `corpus-v1`
- Status: ACCEPTED 2026-12-02 (the owner gave this decision to the agent in a written one-time exception, 2026-12-01). It closes the open question "where" of D-new-fetcher-01.
- Facts: the raw pages are 89 files, 3.1 MB; a zip file is 0.68 MB [run, 2026-12-02].
- Decision: the raw pages of `corpus-v1` are kept as one zip file, with its `sha256`, in the private project records of the team, outside this repository. Each team member has a copy.
- Options: (a) this decision; (b) commit the raw pages (D-new-fetcher-01 option a, rejected); (c) a private repository for project data; (d) one laptop only (no copy).
- Weak points: the private records are not a managed data archive. A person outside the team cannot parse the raw bytes of `corpus-v1` again.
- Test that can show it is wrong: RAG 10.1 must show a new parse from the source files of `corpus-v1`, or a team member cannot get the zip file when a parse from the raw pages is necessary. Then (c), or a public archive, is necessary.
- Reason (owner): see Status. The agent chose (a): it is private, each member has a copy, and it needs no new service.

### D-new-libraries-01: Vector store — exact cosine search with numpy
- Status: ACCEPTED 2026-12-02 (decided by the agent at the owner's request; confirmed by the owner). Card RAG 4.1. Research: `docs/research/libraries.md`, slot 1.
- Facts: `corpus-v1` has 602 sections and 46,569 words [verified, `data/manifest.csv` and README, 2026-12-02]. The baseline chunks (about 1,000 tokens) give fewer than 100 vectors. The fix1 chunks (at most about 500 tokens, one or more for each section) give more than 602 vectors, but fewer than about 1,000. 1,000 x 1536 float32 is about 6 MB. numpy is BSD-3-Clause [verified, numpy LICENSE at v2.5.5, 2026-12-02]. Chroma uses HNSW, an approximate index [verified, Chroma docs, 2026-12-02].
- Decision: one float32 matrix of the vectors and one list of the chunk metadata. The region filter (fix2) is a boolean mask. The top k comes from a stable sort of the cosine scores. Exact search, so the same query gives the same result.
- Options: (a) numpy (this decision); (b) sqlite-vec 0.1.9 (MIT or Apache-2.0, no dependencies, metadata columns in the search `WHERE`); (c) Qdrant local mode or LanceDB (Apache-2.0, 8 direct dependencies each); (d) Chroma (rejected: approximate search, 28 direct dependencies).
- Weak points: we write the store code (about 20 lines: save, load, mask, sort); there is no index and no query language. numpy 2.5 needs Python 3.12 or later, so the lock can hold two numpy versions (2.4.6 for Python 3.11).
- Test that can show it is wrong: the store code without its tests is more than about 40 lines, or a later card needs a filter that a mask cannot express. Then use (b).
- New facts (owner review, 2026-12-02): Chroma 1.5.9 needs onnxruntime [verified, PyPI chromadb, 2026-12-02]; onnxruntime 1.32.0 has wheels for Python 3.11 to 3.14 only and no source package [verified, PyPI onnxruntime, 2026-12-02], so Chroma does not install on Python 3.15. In 27 Upwork RAG job posts (2026-11-07 to 2026-12-02), clients named pgvector or PostgreSQL in 9, Pinecone in 6, Qdrant in 5 and Chroma in 2 [run, Upwork job search, 2026-12-02]. No post asked for a specific local store for a demo.
- Reason (owner): at fewer than 1,000 vectors, the store does not change the measured result, so the simplest exact store is correct. The store is one module behind one interface; the README tells clients that it maps to pgvector, Pinecone or Qdrant (card RAG 11.1).

### D-new-libraries-02: BM25 keyword search — SQLite FTS5 from the Python standard library
- Status: PROPOSED 2026-12-02 (card RAG 4.1). Research: `docs/research/libraries.md`, slot 2.
- Owner, 2026-12-02: the decision is made in card RAG 7.3 (fix3a) with the dev-set test below, not before (RULES.md §4: measure, do not guess). Note for that card: FTS5 joins plain terms with AND, so a full question matches almost no chunk. Join the quoted terms with `OR`.
- Facts: SQLite is public domain, "for any purpose, commercial or non-commercial" [verified, sqlite.org/copyright.html, 2026-12-02]. FTS5 with `bm25()` and an `UNINDEXED` region column works in the project environment (uv, Python 3.15.2, SQLite 3.53.1) on the contributor's Windows laptop [run, 2026-12-02]. `bm25()` uses `k1` = 1.2 and `b` = 0.75, and these values cannot be changed [verified, sqlite.org/fts5.html, 2026-12-02].
- Decision: the fix3a keyword search is an FTS5 table in the standard `sqlite3` module. The region filter is in the same `WHERE`. No new dependency.
- Options: (a) FTS5 (this decision); (b) bm25s 0.3.17 (MIT, needs numpy); (c) tantivy 0.27.0 (MIT); (d) rank-bm25 (rejected: last release 2022).
- Weak points: `k1` and `b` are fixed. The `MATCH` text has its own query syntax: each term of a question must be quoted, or a question with quotes, hyphens or the words `AND`, `OR`, `NEAR` fails or changes meaning. The SQLite version comes from the Python build, so a different Python can give a different SQLite.
- Test that can show it is wrong: on the 15 dev questions, compare the recall@20 of FTS5 and bm25s against the gold sections. If bm25s finds the gold section for 2 or more questions that FTS5 does not find, use (b).
- Test result (card RAG 7.3, 2026-12-04) [run, probe on the contributor's laptop: the fix1 chunks of `corpus-v1` (437), the 12 answerable dev questions, a gold section found when a top-20 chunk holds it by the rule of the section hit metric (§2.17, 200 characters), each gold section of a question found; bm25s 0.3.17 with `k1` 1.2 and `b` 0.75 (the FTS5 values) in a temporary uv environment, not in `uv.lock`]: with no region filter, FTS5 11 of 12, bm25s 12 of 12 (FTS5 does not find a gold section of d-multi-02 in its top 20); with the region filter of fix2, which fix3a uses, both 12 of 12. bm25s finds 1 question more, not 2, so the test does not show (a) wrong. Proposed: keep (a).
- Reason (owner): ______
- Status: ACCEPTED 2026-12-05, option (a) FTS5, decided by the agent at the owner's request, 2026-12-05. Reason: the test result does not reach its rule ("2 or more questions"): bm25s finds 1 more question with no region filter and none more with the region filter of fix3a. FTS5 adds no dependency.

### D-new-libraries-03: Reranker — `claude-haiku-5-5` as the reranker
- Status: ACCEPTED 2026-12-05 (owner): no reranker in `fixed` (see "Owner decision" below). PROPOSED 2026-12-02 (card RAG 4.1). Research: `docs/research/libraries.md`, slot 3.
- Owner, 2026-12-02: the decision is made in card RAG 7.4 (fix3b) with the dev-set test below, not before.
- Facts: D-new-setup-02 (brief, decision 0032) permits no local language model, so a local cross-encoder (sentence-transformers, flashrank, bge-reranker) needs an owner exception. The `cross-encoder/ms-marco-*` weights are trained on MS MARCO, which is "intended for non-commercial research purposes only" [verified, microsoft.github.io/msmarco, 2026-12-02]. Voyage `rerank-3-lite` costs USD 0.02 for each 1M tokens, and the first 200M tokens are free [verified, Voyage pricing, 2026-12-02]. A hard spend limit for Voyage or Cohere was not found [unknown]; this fact is not a reason for the decision.
- Decision: fix3b sends the question and the fused top 20 chunks to `claude-haiku-5-5` in one call and keeps the 4 chunks that it ranks first. The call goes through the same cache and the same token and cost log as the answer calls (brief rule 7). No new provider and no new key.
- Options: (a) `claude-haiku-5-5` as the reranker (this decision); (b) Voyage `rerank-3-lite` API (SDK `voyageai`, MIT): a trained reranker, but a third provider, key and cost source; (c) Cohere Rerank (SDK MIT; price not shown); (d) a local cross-encoder (needs an owner exception to decision 0032).
- Weak points: it is not a trained reranker, so its quality is not known until we measure it. `claude-haiku-5-5` has no temperature setting, so the order can change between runs. One call holds about 21,000 input tokens: at USD 0.10 for each 1M input tokens, this is about USD 0.002 for each question, plus the output tokens. The prompt that asks for a ranked list is our own code.
- Test that can show it is wrong: run fix3b on the 15 dev questions 3 times. If the kept top 4 changes for 2 or more questions between runs, or if Voyage `rerank-3-lite` puts the gold section in the top 4 for 2 or more questions more than (a), use (b).
- Test result (cards RAG 7.1 to 7.4, 2026-12-05) [run, commit `4b11b43`, `logs/commands/191-ablation-start.txt`, `eval/ablation.md` §2.3]: the kept top 4 changes for 11 of 15 questions between the 3 runs. The test shows that (a) is wrong. The gold page is in the top 4 of each run for 12 of 12 answerable questions. The Voyage part of the test did not run (a third provider and key). The mean rerank call has 4,985 input tokens and costs USD 0.000751, not the estimate of about 21,000 tokens. `fix3a` → `fix3b`: correct score 0.750 → 0.833 (one question, no clear change), mean cost 0.000486 → 0.001279 USD, latency p50 3580 → 7261 ms.
- Owner decision, 2026-12-05: a new option (e): no reranker in `fixed`. Options (a) and (b) are not used. `fixed` = `fix3a` + the grounded prompt of fix4. The code of fix3b and fix3b-top6 and their results stay as the record of the ablation.
- Reason (owner): chose the agent's recommendation, 2026-12-05: the gain is one question, the cost is 2.6 times and the latency 2 times, and the kept chunks change between runs. Option (b) adds a provider, a key and new card work for a gain that is not shown.

### D-new-questions-01: Development and test sets have no topic in common
- Status: ACCEPTED 2026-12-02 (owner, chat of RAG 3.1).
- Facts: 11 of the 20 topics of `data/topics.csv` have a GB/NI difference [run, `data/topics.csv` of `corpus-v1`, 2026-12-02]. The plan needs 14 trap questions: 4 in the development set (card RAG 3.2) and 10 in the test set (card RAG 3.4). Card RAG 3.2 says: use topics that the test set does not use, where possible.
- Options: (A) the two sets have no topic in common, and the validator stops when a topic is in both sets; (B) the test trap questions use 10 different topics, the development trap questions use the same topics with different facts, and the README tells the overlap.
- Decision: A. The development set gets its own topics: 4 topics with a difference (for the 4 trap questions) and 2 or 3 topics with no difference. The test set uses only the other topics. The 10 test trap questions use the other 7 topics with a difference; 3 of these topics get two trap questions, one with a GB asker and one with an NI asker. The validator (ARCHITECTURE.md §2.8) finds the topics of each question from its gold source pages and stops when a topic is in both sets. It does this check when it checks the two sets together: the `make` default after card RAG 3.3, and the run of card RAG 3.8 before the freeze.
- Why not B: the fixes are tuned on the development set. When a test topic is also a development topic, a result on that topic can come from tuning, and the README cannot say that the two sets are separate.
- Weak points: the test trap questions cover 7 topics, not 10. A fix that works only on the development topics is not seen before the test run. The development set is small (15 questions on 6 or 7 topics), so its numbers vary more.
- Test that can show it is wrong: the 7 test topics with a difference cannot give 10 trap questions with a clear gold answer and a gold source in the asker's region (card RAG 3.4). Then the owner decides again.
- Reason (owner): "Separate topics" (2026-12-02).

### D-new-eval-01: The `answer()` contract — 7 keys, exact refusal text, gold-source form of `section`
- Status: ACCEPTED 2026-12-02 (owner, chat of RAG 5.1). Cards RAG 4.6 and RAG 5.1. The contract is in ARCHITECTURE.md §2.2. The code is in `src/ragdemo/contract.py`. The contract test is in `tests/test_answer_contract.py`.
- Facts: the brief §5.3 and PLAN.md R-06 give the signature and the 7 keys. They do not give the types of the items, the errors, or the meaning of `refused` and `section` [verified, brief §5.3, 2026-12-02]. The gold sources have the form `<section url>#<anchor>` (D-new-parser-11). The baseline chunks have no section metadata (brief §5.2).
- Decision:
  1. `refused` is true only when `answer` is the refusal text "This isn't covered by these documents." (R-02). A refusal has no cited URL.
  2. A source `section` is `<section url>#<anchor>` (the gold-source form) when the version knows the section. Else it is `""` (the baseline).
  3. `cited` is a list of URLs with no repeat. It can hold a URL that is not in `sources`. The pipeline does not remove it, and the citation metrics count it as wrong.
  4. The result has exactly the 7 keys, with strict types.
  5. A wrong input raises `AnswerInputError` before any API call. Other errors are not caught.
  6. The contract goes to `main` in its own pull request, before the runner. Then the pipeline (RAG 4.6) can import it.
- Options for `refused`: (a) the exact text (this decision); (b) each version sets it with its own rule, and the judge checks refusals. Options for `section`: (a) the gold-source form (this decision); (b) the heading text.
- Weak points:
  - A baseline answer that refuses in its own words has `refused` false. So `refused` shows only R-02 (the exact sentence), and it must not be the only input of the refusal metric. D-new-eval-04 gives the fix.
  - The baseline gets `section` `""`, so its Hit@4 can match only on `url`.
  - Each version must call `check_answer_inputs` first.
- Test that can show it is wrong: in the baseline dev run (card RAG 6.x), the judge refusal labels agree with the hand labels on less than 80% of the dev answers (card RAG 5.9). Then the refusal metric needs a different judge prompt before the test run.
- Reason (owner): "Exact sentence" and "Gold-source form" (2026-12-02).

### D-new-eval-02: The test-run guard of the eval runner
- Status: ACCEPTED 2026-12-02 (owner, chat of RAG 5.1). Card RAG 5.1. ARCHITECTURE.md §2.12.
- Facts: the hash check alone does not stop a person who changes `questions/test.jsonl` and also writes a new `eval/frozen.sha256` (ARCHITECTURE.md §2.10). R-08: the test set runs exactly two times.
- Decision: before a run on `test`, the runner does these checks:
  1. It calls `check_frozen`.
  2. It compares `questions/test.jsonl` with `git show test-set-frozen:questions/test.jsonl`, byte for byte.
  3. It stops when the working tree has changes outside `results/`.
  
  It writes `results/<version>/test/run.json` (git commit, config hash, test-set hash, times). It continues an incomplete run only with the same commit, config and question file. It refuses a second complete run unless `--force`. `--force` moves the old results to `results/<version>/test/superseded/<time>/` and logs a WARNING.
- Options: (a) this full guard; (b) the card minimum: `check_frozen` and `run.json` only.
- Weak points: the runner needs `git` and the tag in the clone. A fresh clone without tags fails until `git fetch --tags`. A person can still delete `run.json` by hand; the git history of `results/` shows it.
- Test that can show it is wrong: a correct test run on a clean clone at `baseline-v1` is refused. Then the guard has a bug or is too strict.
- Reason (owner): "Full guard" (2026-12-02).

### D-new-metrics-03: Faithfulness metric — Ragas 0.4.4 with our client wrapper
- Status: ACCEPTED 2026-12-03 (owner, session 5 chat: the owner accepted the agent's recommendation). Card RAG 5.3. Research: `docs/research/ragas-faithfulness.md`.
- Facts: Ragas 0.4.4 is the latest release (2026-11-14), Apache-2.0 [verified, https://pypi.org/project/ragas, 2026-12-03]. Faithfulness = supported statements / all statements, with two model calls for each answer [verified, `metrics/collections/faithfulness/metric.py` at v0.4.4]. Ragas uses `instructor` with Chat Completions, sends `temperature=1.0` for `gpt-5` to `gpt-19` model names, and does not return token usage [verified, `llms/base.py` at v0.4.4]. `instructor` retries a reply that does not parse 3 times by default [verified, `instructor/v2/core/client.py`]. Ragas sends usage data unless `RAGAS_DO_NOT_TRACK=true` [verified, `_analytics.py` at v0.4.4]. `uv add ragas==0.4.4` resolves with the pins of `pyproject.toml` and adds 66 packages, with `instructor` 1.18.0 (Ragas does not pin it; `uv.lock` does) [run, owner's laptop, `logs/commands/144-add-ragas.txt`]; each new package has a licence that permits commercial use (README "Tools and licences") [verified, the licence files of the installed wheels, `logs/commands/146-licences.txt`, 2026-12-03].
- Decision: the faithfulness metric uses `ragas.metrics.collections.Faithfulness` of `ragas==0.4.4`. Ragas gets a wrapper around our OpenAI client: one call log line for each call, a cache, no `temperature` and no `top_p`, `max_retries=0` for the SDK client and for `instructor`, a reply that is not complete is an error, and tracking is off before `ragas` is imported. It is made as an isolated component with card RAG 5.5 (contract: `rag-eval-metrics/grounding/CONTRACT.md`, ARCHITECTURE.md §2.20 after the integration).
- Options: (a) this decision; (b) the same two-step claim check on our judge core (two prompts, the Responses API, no new package).
- Weak points: 66 new packages; a second judge API (Chat Completions); a Ragas upgrade can change its prompts (the version is pinned).
- Test that can show it is wrong: a unit test with a fake client shows more than one call for a reply that does not parse, or the model test shows that `gpt-6-luna` refuses the Ragas request on Chat Completions. Then the metric changes to option (b).
- Reason (owner): the brief (§5.5) and card RAG 5.3 name Ragas, and the clients of the demo know it; the rules of RULES.md §7 are kept by the wrapper.

### D-new-metrics-04: Results of the runs are in git
- Status: ACCEPTED 2026-12-03 (owner, session 5 chat: the owner accepted the agent's recommendation). Cards RAG 5.8, 6.1. Handover 26, open question 3.
- Decision: `results/<version>/<set>/` (`run.json`, `outputs.jsonl`, `scores.jsonl`, `table.md`, `table.csv`) goes into git for the dev set and the test set. `cache/` stays out of git.
- Options: (a) this decision; (b) only the tables in git; (c) no results in git.
- Weak points: the repository gets larger with each run (a dev run is about 250 KB); an answer text in git can hold a model error that a reader takes as advice (the README says that the answers are model outputs).
- Test that can show it is wrong: a results file holds a key, a contact detail or company information (the review before each push, RULES.md §8). Then the file is removed from the commit before the push.
- Reason (owner): each number in the README must match a file that a reader can check (brief §9, acceptance criterion 3).

### D-new-metrics-07: Faithfulness model — gpt-6.1-terra for both Ragas calls
- Status: ACCEPTED 2026-12-04 (owner, session 5 chat; measurement 2026-12-03 and 2026-12-04). Cards RAG 5.3, 5.9.
- Facts: with `gpt-6-luna`, the verdict step gave 0 to a statement that repeats its passage in other words ("you get" for "you have the right to") [run, T-faithclient-07, 2026-12-03]. On the 12 answerable dev answers (214 statements, the same statements for each setting), the verdicts of `gpt-6-luna` medium, `gpt-6-luna` high and `gpt-6.1-terra` medium differed on 22 statements; dev means 0.652, 0.669 and 0.715 [run, `logs/commands/159-faith-compare.txt`]. The owner labelled the 22 statements blind (20 labelled, 2 unsure): agreement 9, 6 and 14 of 20 [owner's labels, 2026-12-04]. Price of `gpt-6.1-terra`: USD 1.00 / 5.00 for each million input / output tokens, 10 times `gpt-6-luna` (ARCHITECTURE.md §5.2); one dev score is about USD 0.30.
- Decision: the parameter `faithfulness_model: gpt-6.1-terra` (config/eval.yaml) is the model of both Ragas calls. The other judge metrics stay on `judge_model` (`gpt-6-luna`, D-new-metrics-02). `gpt-6.1-terra` is the next judge model of D-new-setup-06.
- Options: (a) this decision; (b) `gpt-6-luna` medium, with the limit documented (9 of 20); (c) `gpt-6-luna` high (6 of 20); (d) a changed Ragas verdict prompt (no longer standard Ragas).
- Weak points: 20 labels from one person, who was unsure of some; `gpt-6.1-terra` marked 4 statements of general advice as supported that the passages do not state (it is less strict); the statement step with `gpt-6.1-terra` was not measured (the comparison kept the statements of `gpt-6-luna`); two judge models in one score.
- Test that can show it is wrong: the hand check of card RAG 5.9 finds that `gpt-6.1-terra` agrees with the hand labels on fewer than 80% of the checked faithfulness verdicts. Then the choice is made again with the larger sample.
- Reason (owner): keep `gpt-6.1-terra` ("we saved Terra", 2026-12-04): its verdicts agree best with the owner's labels, and the extra cost (about USD 0.20 for each dev score, about USD 3 to 4 for the rest of the project, in the limit of USD 10 a month) is acceptable.

### D-new-app-01: HTTP server of the local app — FastAPI with uvicorn
- Status: ACCEPTED 2026-12-03 (owner). Card RAG 9.1. ARCHITECTURE.md §2.25.
- Facts: FastAPI 0.165.1 is MIT; uvicorn 0.55.0, starlette 1.10.0 and click 8.5.1 are BSD-3-Clause; annotated-doc 0.0.7 is MIT [run, `License-Expression` of each installed package at the locked version, 2026-12-03]. These are the 5 new runtime packages in `uv.lock`; the test client adds httpx 0.29.0 and httpcore 1.0.9 (BSD-3-Clause, development group only). `fastapi run` binds 0.0.0.0 by default; uvicorn binds 127.0.0.1 by default [reported, FastAPI and uvicorn documentation, 2026-12-03].
- Decision: FastAPI for the routes, the request check and `/docs`; uvicorn as the server. `make app` starts `uvicorn ragdemo.app:create --factory --host 127.0.0.1` (PLAN.md R-15).
- Options: (a) FastAPI with uvicorn (this decision); (b) Starlette with uvicorn (fewer packages, no request model); (c) `http.server` of the standard library (no new package; we write the routing, the JSON check and the static file).
- Weak points: 5 new runtime packages. A person who starts the app with `fastapi run` binds it to each network interface.
- Test that can show it is wrong: a package in `uv.lock` that does not have an MIT, BSD or Apache licence, or a Python version of `requires-python` with no wheel for a new package.
- Reason (owner): many Upwork clients know FastAPI; the licences are checked before the merge (README.md "Tools and licences").

### D-new-app-02: Page technology — one static HTML file with plain JavaScript
- Status: ACCEPTED 2026-12-03 (owner). Cards RAG 9.2 and 9.3. ARCHITECTURE.md §2.26.
- Decision: `app/index.html` holds the page, its CSS and one module script. The API serves it at `GET /`. There is no Node toolchain and no build step.
- Options: (a) one static file (this decision); (b) a front-end framework with a Node build step.
- Weak points: no components; each state is DOM code that we write.
- Test that can show it is wrong: a state of card RAG 9.3 that plain DOM code cannot show in approximately 200 lines.
- Reason (owner): one toolchain (uv) for `make app` and for the fresh-clone test (card RAG 10.2).

### D-new-app-03: Card RAG 9.1 is not an isolated component
- Status: ACCEPTED 2026-12-03 (owner). Handover 24, section 4. RULES.md §6.
- Decision: the API is made in the main project, in the same chat as the page.
- Reason (owner): the contract of the API is `answer()` (ARCHITECTURE.md §2.2), which has a contract test. The API only changes the result to JSON and the errors to HTTP status codes.

### D-new-metrics-09: A complete dev run of an older commit is reused
- Status: ACCEPTED 2026-12-04 (owner, session 5 chat: the owner chose the agent's recommendation). Card RAG 5.8. ARCHITECTURE.md §2.12.
- Facts: `make eval VERSION=baseline SET=dev` stopped on the saved dev run of commit `6d0f592` ("the saved results come from a different version, set, commit, config or question file") [run, `logs/commands/172-make-eval-dev.txt`, 2026-12-04]. The results are committed (D-new-metrics-04), so HEAD is never the commit of a saved run.
- Decision: on `dev`, a complete run whose `run.json` differs only in `git_commit` is reused (`changed_files` and the times are not compared, as before): no `answer()` call, the old `run.json` stays, one INFO line names the old commit. An incomplete run of another commit, or a change of version, set, config or question file, still stops. The test set rules do not change.
- Options: (a) this decision; (b) keep the rule and use `make score` and `make table` on a saved run; (c) a new paid run with `FORCE=1` after each commit.
- Weak points: a code change after the run does not show in the saved answers; the table header gives the commit of the run, not HEAD.
- Test that can show it is wrong: T-runner-13, or a table whose header commit is not the commit of its answers.
- Reason (owner): chose (a), 2026-12-04.

### D-new-fix4-01: The reply of fix4 — structured output and no fallback parser
- Status: ACCEPTED 2026-12-05 (owner, option (a)). PROPOSED 2026-12-04 (card RAG 7.5, handover 27 §4).
- Facts: card RAG 7.5 asks for "Structured output (JSON: answer, citations, refused) and a parser with a fallback". RULES.md §7 does not permit a silent fallback. The Anthropic API constrains a reply to a JSON schema with `output_config.format` (`json_schema`), and then the text block is valid JSON of that schema [reported, Anthropic API skill `python/claude-api/tool-use.md`, 2026-12-04]; that this works for `claude-haiku-5-5` is not tested [unknown] (model test T-fix4-08). The citation score (RAG 5.5, ARCHITECTURE.md §2.20 Part B) reads the `[n]` markers of the answer, and a `cited` list that does not agree with the markers stops the score (handover 27 §3).
- Decision (preferred, option A): the schema is `{"answer": string, "refused": boolean}`, with no `citations` field. `cited` comes from the `[n]` markers of the answer (ARCHITECTURE.md §2.34), so `cited` and the markers cannot disagree. There is no fallback parser: a reply that is not this JSON, a `refused` value that does not agree with the exact refusal text, or a marker of a source that does not exist raises `GenerateError` (`generate: <cause>`), and the run stops (the runner keeps the answers that were done; a new run continues from them).
- Options:
  - (a) no fallback, as above (this decision);
  - (b) a fallback: a reply that does not parse is used as plain text with `refused` false and no citation; each case writes a WARNING log line and is counted in the run (`run.json`), so it is not silent;
  - (c) a `citations` field in the schema (the card text), checked against the markers.
- Weak points of (a): one bad reply stops the dev run and needs a new run (the cost of the questions that are done is not paid again, because the runner keeps them). A model that writes a marker of a source number that does not exist stops the run, also when the rest of the answer is good.
- Test that can show it is wrong: run fix4 on dev (T-fix4-08). If the run stops on a reply error, or if the structured output is not supported for `claude-haiku-5-5`, use (b).
- Reason (owner): the test (T-fix4-08, fix4 dev run of `af7e8bc`, 2026-12-05) did not show that (a) is wrong. All 15 replies of `claude-haiku-5-5` were valid structured output, with no reply error and no stop [run, `results/fix4/dev/`]. A fallback would hide reply errors (RULES.md §7). If a run stops, the runner keeps the answers that are done.

### D-new-baselineruns-01: Card RAG 6.1 makes a new baseline dev run on the code of `baseline-v1`
- Status: ACCEPTED 2026-12-05 (decided by the agent at the owner's request, 2026-12-05). Cards RAG 6.1 and RAG 6.2. Handover 32 §4 item 1, handover 33 §4 item 1.
- Facts:
  - The earlier baseline dev run is of commit `cbefa6f`. At the start of that run, `src/ragdemo/eval/runner.py` and `src/ragdemo/eval/table.py` had uncommitted changes [run, `results/baseline/dev/superseded/20261205T145654780466Z/run.json`, 2026-12-04].
  - From `cbefa6f` to `ca598d3`, 14 files in `src/` changed (793 lines added, 57 removed). The baseline path is in these files: `index/chunk.py`, `index/embed.py`, `retrieve/vector.py`, `generate/baseline.py`, `pipeline.py`, `settings.py`. `config/baseline.yaml` and `prompts/baseline.txt` did not change (D-new-fixes-05) [run, `logs/commands/193-start.txt`, 2026-12-05].
  - The current chunker gives the same baseline chunks as the saved index: sha256 `e3ad8c74…`, 44 pages, 82 chunks [run, `logs/commands/193-start.txt`, 2026-12-05].
  - The baseline dev numbers change between runs. The first two runs gave correctness 0.750 and 0.667 [reported, STATE.md, 2026-12-04].
- Decision: card RAG 6.1 does a new dev run of the current code with `FORCE=1`, then scores it and makes its table. The runner moves the old answers and the old `run.json` to `superseded/`. The agent moves the old `scores.jsonl`, `table.md` and `table.csv` to the same folder. The owner makes the tag `baseline-v1` on the merge commit of this run on `main`. The test run (card RAG 6.2) uses the code of that tag.
- Options:
  - (a) a new dev run on the current code (this decision);
  - (b) use the dev run of `cbefa6f` again (D-new-metrics-09), and make the tag on the current code.
- Weak points of (a):
  - It costs money: USD 0.184571 for 70 calls (answers and scores) [run, `make costs` before and after, `logs/commands/194-dev-run.txt`, 2026-12-05].
  - The dev numbers of the baseline move a little. The comparisons in `results/compare/` and `eval/ablation.md` §2 keep the run of `cbefa6f`.
  - The old scores and the old table are only in `superseded/` and in the git history.
- Weak points of (b): the code of the test run has no dev check (card RAG 6.1: fix the bugs of the pipeline or the metrics before the test run). A change in the baseline path after `cbefa6f` shows first on the test set, and the test set runs one time only (R-08).
- Test that can show (a) is wrong: compare the parts of the run that do not change with the sampling of the model. These parts are the chunks and the retrieved sources (URLs and texts) of each question. If they are the same as in the run of `cbefa6f`, and the new run has no error, the new run gave no information that (b) did not give. Result [run, `results/baseline/dev/`, 2026-12-05]:
  - The chunks are the same.
  - The sources of each of the 15 questions are the same.
  - The run had no error.
  - So for the retrieval, (b) was sufficient. The answer step of the current code (`generate/baseline.py`, `pipeline.py`) ran without an error for the first time in this run. The decision stays: the test did not show that (a) is wrong for the answer step.
- Reason (agent, at the owner's request): card RAG 6.1 is the check of the code that runs on the test set, and the test set runs one time. The cost is small against the risk of a test run on code with no dev check.

### D-new-final-02: The values of `config/fixed.yaml`
- Status: ACCEPTED 2026-12-05, option (a) with two additions, decided by the agent at the owner's request, 2026-12-05: fix5 and fix5-top8 use the prompt `grounded-v2` (D-new-fixedv1-01), and the selected version runs 2 more times on dev (D-new-fixedv1-02). The selection rule stays as written below. Changed later the same day: both versions ran 3 times (D-new-fixedv1-06), and the owner selected `fix5-top8` against this rule (D-new-fixedv1-07). PROPOSED 2026-12-05 (card RAG 7.6, handover 33 §4 item 2), selected by the contributor's agent.
- Reason (agent, at the owner's request): the two runs test the most probable cause of the faithfulness drop at fix1 for about USD 0.12 more, before the one test run of `fixed`; the selection uses faithfulness, which changed little between baseline runs (0.658, 0.660), and the correct score only stops a version that loses two answers or more, so the noise of the correct score (handover 34 §4 item 1) does not select the version.
- Facts: the dev runs of `eval/ablation.md` §2 [run, owner, 2026-12-05]; D-new-libraries-03 ACCEPTED: no reranker. The fix1 chunks have a mean of 149 tokens, the baseline chunks 742 [run, `data/index/<v>/chunks.jsonl`, tiktoken `cl100k_base`, 2026-12-05].
- Decision (preferred): `fixed` = fix1 + fix2 + fix3a + the grounded prompt (`config/fix5.yaml`), with the `top_k` of the better of two dev runs: `fix5` (top 4) or `fix5-top8` (top 8). The better run has the higher faithfulness, if its correct score is not lower by two or more answers; else `fix5`. `fix2` stays (`eval/ablation.md` §5, item a). The owner copies the values into `config/fixed.yaml` (the bytes change, so the `fixed` runs start new) and tags `fixed-v1`.
- Options:
  - (a) preferred, above.
  - (b) `fix5` with no second run (the handover 33 minimum): one paid run less, but the cause of the faithfulness drop (§5, item b) is not tested.
  - (c) `fix5` with `top_k` 6 (handover 33 §4): a smaller step than 8; 6 chunks give about 900 tokens, still less than one third of the baseline source text.
- Weak points of (a): two paid dev runs (about USD 0.12 each, handover 33); 15 dev questions, so a difference of one answer is "no clear change"; a top 8 adds input tokens to each answer (a small cost).
- Test that can show it is wrong: the two dev runs (T-fix5-03). If `fix5-top8` does not raise faithfulness, the small chunks are not the cause, and the owner selects `fix5`.

### D-new-fixedv1-01: Two prompt rules against the unsupported citations of fix4, in a new prompt `grounded-v2`
- Status: ACCEPTED 2026-12-05, decided by the agent at the owner's request, 2026-12-05 (`eval/ablation.md` §6, handover 35 §3).
- Facts: 21 of 49 fix4 citations are not supported; by cause, A 5 (a fact of the asker that is only in the question), B 9 (one sentence with facts of two or more sources), C 7 (a rule with a different scope from the source, only in trap and multi questions) [run, `eval/ablation.md` §6, 2026-12-05]. The owner's card comment of RAG 7.6 (2026-12-05) asks for a prompt fix in `config/fixed.yaml` before RAG 8.1.
- Decision: `prompts/grounded-v2.txt` = `prompts/fixed.txt` + a rule for cause B (one fact in each sentence, with the source of that fact) + a rule for cause C (keep each condition, exception and limit that the source gives for a rule; add none). fix5 and fix5-top8 use it from their first dev run. `prompts/fixed.txt` does not change (ARCHITECTURE.md §2.35).
- Options: (a) the two rules before the fix5 runs (this decision); (b) the two rules only if faithfulness stays low after the fix5 runs (the contributor's proposal): a prompt change after the runs needs the paid runs again; (c) edit `prompts/fixed.txt`: the committed fix4 results then no longer agree with the prompt of their version.
- Weak points: the dev questions gave the causes, and the same dev questions measure the result, so the dev gain can be larger than the test gain (the test set is not used, R-08). The fix5 runs measure the prompt rules and the removal of the reranker together, not one at a time. A rule "one fact in each sentence" can make the answers longer.
- Test that can show it is wrong: the fix5 dev run (T-fix5-03). If its supported citations are 28 of 49 or a lower share (fix4: 0.571), or the correct score is lower than fix3a by two answers or more, the rules do not help; then the owner decides between `grounded` and `grounded-v2` for `config/fixed.yaml`.

### D-new-fixedv1-02: The sampling noise before the one test run of `fixed`
- Status: ACCEPTED 2026-12-05, decided by the agent at the owner's request, 2026-12-05 (handover 34 §4 item 1).
- Facts: three baseline dev runs with the same retrieval gave correctness 0.750, 0.667 and 0.833 [run, `results/baseline/dev/` and `superseded/`, 2026-12-05]; the ablation versions are between 0.667 and 0.833 (`eval/ablation.md` §2). The test set runs one time for each version (R-08).
- Decision: options (a) and (b) together. The selected fix5 version (D-new-final-02) runs 3 times on dev in total, at the same commit. `eval/ablation.md` gives the dev spread of `baseline` (3 runs) and of `fixed` (3 runs). Card RAG 8.2 gives one test run of each version with a noise statement: the two dev spreads, and the count of test questions whose label changes between `baseline` and `fixed`.
- Options: (a) one test run and a noise statement only; (b) more dev runs only; (c) a second test run of a version: not permitted (R-08); (d) `temperature` 0 for `fixed`: not possible for a fair comparison, because the baseline test run is done (`baseline-v1`), and D-new-setup-10 replaced temperature with effort.
- Weak points: 3 runs give a range, not a confidence interval; the cost is 2 more dev runs (about USD 0.25). The test noise is not measured.
- Test that can show it is wrong: if the 3 runs of `fixed` have a spread larger than the difference between `baseline` and `fixed` on test, the comparison of RAG 8.2 is "no clear change" for that metric, and RAG 8.2 says so.

### D-new-fixedv1-03: The citation judge keeps its input (cause A)
- Status: ACCEPTED 2026-12-05, decided by the agent at the owner's request, 2026-12-05 (`eval/ablation.md` §6, cause A).
- Decision: the citation judge gets the claim and the passage, not the question (ARCHITECTURE.md §2.20 Part B, no change). `docs/limits.md` §3 says that a claim that repeats a fact of the question is scored "not supported".
- Options: (a) no change (this decision); (b) give the question to the citation judge: a new metric, so each version and the baseline test run must be scored again (judge calls, no new answer call), and the hand check of card RAG 5.9 is no longer the check of the metric.
- Weak points: the supported-citation share of each grounded version is lower than its true value (5 of 21 unsupported fix4 pairs).
- Test that can show it is wrong: if more than one third of the unsupported citations of the `fixed` dev run are of cause A, the metric hides the effect of the fix, and the owner opens this decision again.

### D-new-fixedv1-06: Select between fix5 and fix5-top8 on the means of 3 dev runs each
- Status: ACCEPTED 2026-12-05, decided by the agent at the owner's request, 2026-12-05. It changes D-new-final-02 and D-new-fixedv1-02 (new fact below).
- Facts: run 1 of each version [run, `results/fix5/dev/table.md`, `results/fix5-top8/dev/table.md`, `logs/commands/201-dev-runs.txt`, 2026-12-05]: fix5 correct 0.667 (6/4/2), faithfulness 0.813, supported citations 71/88; fix5-top8 correct 0.792 (8/3/1), faithfulness 0.781, supported citations 61/79. The baseline correct score moved by 0.167 in 3 runs (D-new-fixedv1-02). The difference of correct (0.125) and of faithfulness (0.032) is smaller than that spread. The rule of D-new-final-02 selects fix5 on run 1 (1.5 answer points lower, below the limit of 2), but by the count of "correct" labels the difference is 2 (6 against 8).
- Decision: runs 2 and 3 of both versions at the same code. The rule of D-new-final-02 applies to the means of the 3 runs of each version (correct score in answer points of the 12 answerable questions). The dev spread of both versions goes into `eval/ablation.md`.
- Options: (a) this decision; (b) apply the rule to run 1 only (fix5): the selection is then inside the noise; (c) runs 2 and 3 of the selected version only (D-new-fixedv1-02 as written): the other version keeps one run, so the comparison has 3 runs against 1.
- Weak points: about USD 0.25 more than (c); 3 runs are still few, so the means can be close again. Then the rule still selects (faithfulness first), and `eval/ablation.md` says that the difference is "no clear change".
- Test that can show it is wrong: none within the dev set; the test run of `fixed` (RAG 8.1) shows the result of the selected version only.

### D-new-fixedv1-07: `fixed` = `fix5-top8`, against the selection rule of D-new-final-02
- Status: ACCEPTED 2026-12-05, owner (chat of session 11, answer to the agent's question). It changes the selection rule of D-new-final-02 for this selection.
- Facts: 3 dev runs of each version [run, `eval/ablation.md` §2.4]: mean correct score `fix5` 0.667 (8.0 points; runs 0.667, 0.583, 0.750), `fix5-top8` 0.819 (9.8 points; runs 0.792, 0.833, 0.833), `baseline` 0.750 (runs 0.750, 0.667, 0.833); mean faithfulness `fix5` 0.830, `fix5-top8` 0.786, `baseline` 0.659. The ranges of the runs do not overlap. `fix5` misses all gold sections of `d-trap-04` in each run (wrong in each run); `fix5-top8` answers it correctly in each run.
- Decision: `config/fixed.yaml` has the values of `config/fix5-top8.yaml`. The freeze and the tag `fixed-v1` come at the end of plan C (D-new-fixedv1-09, 2026-12-06). Replaced on 2026-12-06 by D-new-fixedv1-13 (`fixed` = `fix7`).
- Options: (a) `fix5-top8` (this decision); (b) `fix5`, the rule of D-new-final-02 as written: its correct score is lower by 1.8 points (limit 2), but its mean correct score is lower than the baseline's, so the fixed version would be less often correct than the version it fixes.
- Reason (agent, accepted by the owner): the 2-point limit of D-new-final-02 was set for one run of each version; with 3 runs, both differences are larger than the spread of each version. A RAG fix that is less often correct than the baseline is not a fix for the audience of the demo. `fix5-top8` keeps most of the faithfulness gain (0.659 → 0.786) and is correct more often than the baseline (0.750 → 0.819).
- Weak points: the rule changed after the dev results were known (the test set is not used, R-08). Faithfulness is 0.044 lower than `fix5`, and below the target of about 0.85 of the owner's card comment of RAG 7.6. The cost is USD 0.000114 more for each question than `fix5`.
- Test that can show it is wrong: the test run (RAG 8.1). If the correct score of `fixed` on test is not higher than that of `baseline` (`results/baseline/test/`), the gain of the dev runs does not hold on test; RAG 8.2 says so.

### D-new-fixedv1-08: Targets for the test run of `fixed`, fixed before the run; no more tuning on the dev set for `fixed-v1`
- Status: ACCEPTED 2026-12-06, owner (chat of session 11, "ok" to the agent's proposal). The targets stay; the part "no more tuning on the dev set" is replaced by plan C (D-new-fixedv1-09) the same day.
- Facts: the dev set has 12 answerable questions (one answer = 0.083 of the correct score), and one version moves by up to 0.167 between runs (`eval/ablation.md` §2.4). The answer call is 99.6% of the latency of `fixed`; about 80% of its output tokens are thinking tokens (`eval/ablation.md` §2.5).
- Decision: the targets of `eval/ablation.md` §2.6 (correct score, refusals, wrong region, faithfulness 0.85, latency p95 10 s, cost). They do not change after the test run. No more prompt or retrieval change on the 12 dev questions for `fixed-v1`; the remaining errors (`d-multi-02`, `d-trap-02`, faithfulness below 0.85) go to a later version with more dev questions. `answer_effort` stays as in the baseline (D-new-setup-10), so the comparison stays fair.
- Options: (a) this decision; (b) more tuning on the dev set before the test run: with 12 questions, a gain smaller than 2 answers is inside the noise, and each round makes the dev numbers better than the test numbers will be; (c) a lower `answer_effort` for latency: about 3 to 4 s faster (estimate from the token split, not measured), but `fixed` and `baseline` are then not comparable.
- Weak points: the 0.10 limit for "clear" and the 10 s limit are judgements from the dev runs, not from a standard. The test noise is not measured (one run, R-08).
- Test that can show it is wrong: the test run (RAG 8.1) against the table of §2.6; card RAG 8.2 reports each target as pass or fail.

### D-new-fixedv1-09: Plan C before the test run: faster, more dev questions, one quality step; cutoff 21:00
- Status: ACCEPTED 2026-12-06, owner (chat of session 11: "can we achieve C today", then "ok, but set the cutoff to 21:00").
- Facts: the answer call is 99.6% of the latency, and about 80% of its output tokens are thinking tokens (`eval/ablation.md` §2.5). With 12 answerable dev questions, a gain smaller than 2 answers is inside the noise (§2.4). The test set runs one time for each version (R-08), so a change of `fixed` after the test run has no clean test number.
- Decision: before the freeze and the test run, in this order (Trello cards):
  1. RAG 7.7: `fix6` = `fix5-top8` with `answer_effort: low`, 3 dev runs. Kept if its correct score is not lower than `fix5-top8` by 2 answers or more, and its faithfulness is not below the range of the `fix5-top8` runs. It is a separate step of the ablation table, so that the gain of the model setting is not counted as a RAG fix.
  2. RAG 3.9: the dev set from 15 to 35 questions (new questions only on topics that are not test topics; the owner checks each one against its page).
  3. RAG 7.8: 3 runs each of `baseline`, `fix5-top8` and `fix6` on the 35 questions.
  4. RAG 7.9: one quality step (`fix7`) from the errors on the 35 questions, 3 runs; a stronger answer model only if `fix6` loses quality.
  5. RAG 7.6: `config/fixed.yaml` = the best measured version, tag `fixed-v1`; then RAG 8.1.
  Cutoff 21:00 (2026-12-06, Asia/Yerevan): the step that is not measured by then goes to `fixed-v2`, and step 5 starts with the best measured version. The targets of the test run (D-new-fixedv1-08, `eval/ablation.md` §2.6) do not change.
- Options: (a) plan C (this decision); (b) freeze `fix5-top8` now and run the test (speed and quality in `fixed-v2`, with no clean test number); (c) plan A (only `fix6` before the freeze).
- Weak points: more tuning on the dev set before the test run (the larger dev set makes this smaller); `answer_effort: low` changes a setting that the baseline keeps at `medium`, so the before-and-after on test holds a model-setting change (the ablation step shows its part); the new dev questions are written by the agent and checked by the owner in one day.
- Test that can show it is wrong: the 35-question runs (RAG 7.8): if `fix6` or `fix7` is not better than `fix5-top8` by the rules above, `fixed` stays `fix5-top8`.

### D-new-fixedv1-10: The dev set grows from 15 to 35 questions (card RAG 3.9)
- Status: ACCEPTED 2026-12-06, owner (plan C, D-new-fixedv1-09). The 20 new questions were drafted by the agent and reviewed by the agent at the owner's request (owner, 2026-12-06: "You provide the review of them and choose appropriately"); the owner did not check them. The review of each question is in `logs/commands/208-owner-review.txt` (local): 20 kept, 3 changed while drafting, 2 weak points (d-trap-07, d-multi-06). Owner check 2026-12-07 (card RAG 3.10): 19 OK, d-trap-07 dropped; see D-new-fixedv1-14.
- Facts: the test set uses 13 of the 20 topics of `data/topics.csv`; the other 7 are the dev topics (notice periods, parental bereavement leave, rest breaks, sunday working, time off for dependants, tribunal claims, discrimination at work) [run, agent check of `data/topics.csv` against the gold sources, 2026-12-06]. The check "dev and test share no id, question text or topic" (§2.8) stays.
- Decision: `PLAN_COUNTS["dev"]` = 12 single, 9 trap, 7 multi, 7 unanswerable (the proportions of the test set: 15, 10, 8, 7). 20 new questions on the 7 dev topics: 7 single, 5 trap, 4 multi, 4 unanswerable; 11 GB and 9 NI askers. 5 of them use a section that an older dev question also uses, with a different question. Each unanswerable question was checked against all 44 corpus pages (no section covers it).
- Options: (a) 35 on the 7 dev topics (this decision); (b) new topics from new pages: a new corpus version, so all chunks, indexes and runs change; (c) keep 15: a gain smaller than 2 answers stays inside the noise.
- Weak points: all dev questions come from 7 topics, so a fix that helps only these topics is not seen before the test run. The new questions were written and reviewed in one day by the agent; no person checked them. The earlier dev results (15 questions) are not comparable with the new runs; card RAG 7.8 runs baseline, fix5-top8 and fix6 again on the 35.
- Test that can show it is wrong: `make validate-questions SETS="dev test" COMPLETE=1` (T-fixedv1-04) and a later owner check of the 20 questions (open item in the handover); if more than 5 of the 20 need a change, the dev runs of card RAG 7.8 are run again.

### D-new-fixedv1-11: `fix6` (`answer_effort: low`) is dropped
- Status: ACCEPTED 2026-12-06, decided by the agent by the keep rule of D-new-fixedv1-09 (written before the run), under the owner's plan C.
- Facts: run 1 of `fix6` stopped at `d-unanswerable-02` with a reply error (`refused: true` with an answer that is not the refusal sentence); the 13 saved answers have a latency p50 of 4,851 ms for answered questions (`fix5-top8`: 5,882 to 6,086 ms) and a mean of 848 output tokens (`fix5-top8`: 1,016 to 1,108) [run, `eval/ablation.md` §2.7, 2026-12-06].
- Decision: `fix6` is not a candidate for `fixed`; it is not in the 35-question runs of card RAG 7.8. `fixed` keeps `answer_effort: medium`. Its 13 answers are committed as the record of the result.
- Options: (a) drop (this decision); (b) a parser fallback that replaces the answer with the refusal sentence when `refused` is true, then 3 more runs: a change of the reply contract of fix4 to fix5-top8 for a gain of about 1 s; (c) a lower `answer_max_tokens`: thinking counts toward the limit, so long answers can be cut.
- Weak points: one run of 14 calls; the gain and the error rate are not measured well.
- Test that can show it is wrong: none planned; the app latency is card RAG 9.5 (streaming).

### D-new-fixedv1-12: The quality step of plan C: `fix7` = `fix5-top8` with a prompt rule for complete answers (`grounded-v3`)
- Status: ACCEPTED 2026-12-06, decided by the agent under the owner's plan C (D-new-fixedv1-09, card RAG 7.9). Result: the keep rule selected `fix7` (D-new-fixedv1-13).
- Facts: on the 35 dev questions, `fix5-top8` has 16 partial and 4 wrong answers in 84 (3 runs); most partial answers leave out a second option, a document or a first step of the gold answer (`d-trap-02`, `d-trap-06`, `d-trap-03`, `d-single-05`); the one false refusal (`d-single-07`) is a retrieval miss [run, `eval/ablation.md` §2.8, 2026-12-06].
- Decision: `prompts/grounded-v3.txt` = `prompts/grounded-v2.txt` + one rule after the rule on conditions: give each option, step to take first, time limit and document that the sources give for the question; do not stop after the first rule; add no fact that the question does not need. `config/fix7.yaml` = `fix5-top8` with `prompt: grounded-v3`. 3 dev runs on the 35 questions.
- Keep rule (written before the runs): `fixed` = `fix7` if its mean correct score is higher than that of `fix5-top8` (0.857) by 2 points or more (0.071), or its mean faithfulness is higher than the highest `fix5-top8` run (0.861), and no target of `eval/ablation.md` §2.6 is worse on dev than for `fix5-top8` (correct refusals 7/7, wrong region, latency p95 under 10 s, cost). Else `fixed` stays `fix5-top8`.
- Options: (a) this rule (general, from the kind of the partial answers); (b) query rewriting for the retrieval miss of `d-single-07`: one more model call for each question (latency) for one question; (c) no quality step: `fix5-top8` already reaches the faithfulness target on dev.
- Weak points: the rule comes from the dev answers, and the same 35 questions measure it; longer answers can have more unsupported claims (faithfulness) and a higher latency.
- Test that can show it is wrong: T-fix7-03 (the 3 dev runs) against the keep rule.

### D-new-fixedv1-13: `fixed` = `fix7`, by the keep rule of D-new-fixedv1-12
- Status: ACCEPTED 2026-12-06, by the keep rule written before the runs (`logs/commands/211-selection.json`, applied by the owner's block `211-auto.sh` while the owner was away, at the owner's request: "so it'll run auto while I am out"). It replaces D-new-fixedv1-07 (`fixed` = `fix5-top8`).
- Facts: `eval/ablation.md` §2.9: mean faithfulness 0.864 against the limit 0.861; correct score 0.851 against 0.857; partial 9 against 16, wrong 8 against 4 (84 answers); cost 0.000819 against 0.000740 USD; p95 9,147 against 8,242 ms.
- Decision: `config/fixed.yaml` = `config/fix7.yaml`; tag `fixed-v1` on commit `1c6ed61`; the test run (card RAG 8.1) at that tag.
- Weak points: the faithfulness gain is 0.003 above the limit, inside the spread of the runs; the rule counts a faithfulness gain and not the number of wrong answers, which doubled; the latency p95 on dev (up to 9,544 ms) is near the 10 s target.
- Test that can show it is wrong: the test run against `eval/ablation.md` §2.6 (card RAG 8.2).

### D-new-app-07: Streaming of the app — a second entry point `answer_stream()` for the app only
- Status: ACCEPTED 2026-12-06 (owner, session 12: "Add answer_stream() + R-17"). Card RAG 9.5. PLAN.md R-17. ARCHITECTURE.md §2.37.
- Facts: the answer call is 99.6% of the latency of a question (`eval/ablation.md` §2.5) [run, 2026-12-06]. `answer()` returns one `dict` at the end (§2.2), so the app can show nothing before the full answer. PLAN.md R-06 and D-new-eval-01 say that one interface, `answer()`, serves the eval and the app.
- Decision: a second function `pipeline.answer_stream(question, asker_region, version, retry)` for the app. It has the inputs, the input check, the build, the retrieval and the request of `answer()`, and it gives the events `sources`, `text` pieces and `result` (the 7 keys of §2.2). `answer()`, `/ask`, the eval runner, `fixed-v1` and its runs do not change. `/ask` keeps `answer()` with no retry; only `/ask/stream` retries (D-new-app-08). PLAN.md gets R-17; R-06 stays for the eval and `/ask`.
- Options: (a) this decision; (b) a callback parameter of `answer()` (it changes the signature of §2.2 and the contract check); (c) the SDK stream in `app.py` (a second copy of the pipeline steps).
- Weak points: two code paths for the answer call, so the stream request can drift from the measured request; the streamed answer is not measured by the eval (the measured numbers are those of `answer()`).
- Test that can show it is wrong: the request of `stream` is not the request of `generate` plus `stream=True`, or the `result` of `answer_stream()` is not the `answer()` result of the same reply (T-stream-02, T-stream-05).
- Reason (owner): the eval and `fixed-v1` must not change; the app shows the sources and the first words before the full answer.

### D-new-app-08: Retries of the app — our own retry loop, no retry of a timeout
- Status: ACCEPTED 2026-12-06 (owner, session 12: "Add it, but no timeout retry"; RULES.md §7 exception for the app). The loop and its values were selected by the agent. Card RAG 9.5. ARCHITECTURE.md §2.37, §5.6.
- Facts: with `max_retries` more than 0, the `anthropic` 2.16.0 and `openai` 3.62.2 clients retry a connection error and a timeout (`APITimeoutError` is an `APIConnectionError`), and HTTP 408, 409, 429 and 5xx; the wait follows `retry-after-ms` or `retry-after` when the reply gives it, else 0.5 s doubling to at most 8 s; each retry is one INFO log line ("Retrying request …") [verified, copies of the installed files in `logs/commands/214-sdk/` (git-ignored): `anthropic/_base_client.py` `_should_retry`, `_should_retry_exception` and the retry log line; `openai/_base_client.py` `_should_retry` and its retry log line, 2026-12-06].
- Decision: `src/ragdemo/retry.py`: `Retry.call` retries a connection error, HTTP 429 and HTTP 5xx, never a timeout; `app_max_retries` 2 and `app_retry_wait_seconds` 1.0 (doubling) in `config/app.yaml`; one WARNING line for each retry. Only the clients that `build(version, retry)` gets from the app are wrapped. The SDK clients keep `max_retries=0` (`api_max_retries`, §5).
- Options: (a) this decision; (b) the SDK `max_retries` for the app clients (no new code, but it also retries timeouts, 408 and 409, its waits are not parameters, and its log line is INFO); (c) no retry in the app.
- Weak points: about 70 lines of new code and a wrapper around the SDK clients; the `retry-after` header of a 429 is not used.
- Test that can show it is wrong: a 429 of the provider that asks for a wait longer than 3 s (the app fails where the SDK backoff would wait), seen in a WARNING line followed by an error on the page.
- Reason (owner): no retry of a timeout, so the worst wait stays at `api_timeout_seconds` (120 s), not about 3 × 120 s.

### D-new-fixedv2-01: A second fixed version `fixed-v2` for speed and precision
- Status: ACCEPTED 2026-12-06 (owner, session 13, card RAG 12.1: "I accept the questions"; "Budget won't be a problem"). The options and the order of the work were proposed by the agent.
- Problem [run]: on the frozen test set, `fixed` (`fixed-v1`) has a correct score of 0.833 (25 correct, 5 partial, 3 wrong of 33), 2 false refusals (limit 1), faithfulness 0.799 (target 0.85) and a latency p50 / p95 of 5,258 / 9,489 ms (`results/fixed/test/table.md`). In the app, the first words come after about 4.5 s (T-stream-06) and the sources of a new question after 2.7 s (L-app-04).
- Facts:
  - The answer call is 99.6% of the time of a question, and about 80% of its output tokens are thinking; a refusal (a short reply) takes about 1.3 s [run, `eval/ablation.md` §2.5]. `answer_effort: low` gave about 1 s and a reply error (`fix6`, §2.7).
  - Claude Haiku 5.5 accepts `thinking: {type: "disabled"}` at an effort of `high` or lower. Claude Sonnet 5.5 does not accept `disabled`; `thinking: {type: "between_tools"}` turns off the thinking before the reply [verified, platform.claude.com/docs/en/build-with-claude/thinking and …/thinking-troubleshooting, 2026-12-06].
  - Claude Sonnet 5.5 price: USD 2 input and USD 10 output for 1 million tokens [verified 2026-11-27, `docs/research/api-provider.md`; check it again before the first run]. Estimate: about USD 0.007 for each answer, about 9 times `fixed` [unknown until measured].
  - The app loads the index again for each request (`docs/production.md` §2, "Load").
- Decision: `fixed-v2` = `fixed-v1` plus these steps, each one its own row of the ablation table, measured with 3 runs on the 35 dev questions:
  1. `fix8`: retrieval: a maximum number of chunks from one page in the top 8, and a higher rank for a section title that matches the question (the dev miss `d-single-07`: 5 of 8 sources from one page). New parameters with their values in the config.
  2. `fix9a`: `fix8` + Claude Haiku 5.5 with no thinking. `fix9b`: `fix8` + Claude Sonnet 5.5 with no thinking before the reply. The model change is its own row, so that it is not shown as a RAG fix.
  3. The selection of `fixed-v2` from the candidates by the targets of D-new-fixedv2-03, written before the runs.
  4. Separate, not a change of a measured version: the app loads the index one time at the start.
- Options: (A) Haiku with no thinking only (lowest cost; quality can go down); (B) Sonnet 5.5 with no thinking only (higher quality expected; about 9 times the cost; Sonnet writes slower than Haiku); (A and B measured, then selected: this decision); (C) a check call after the answer that removes the sentences with no support (dropped: 1 to 2 s more, and it changes text that the app already streamed).
- Weak points: with no thinking, the grounded JSON reply, the conditions of a rule and the refusals can become worse; a model change makes the difference to the baseline partly a model difference (the ablation row shows its part); the `fix8` values are selected on 35 dev questions only.
- Test that can show it is wrong: no candidate reaches a correct score of 0.90 and a faithfulness of 0.85 (means of 3 dev runs). Then the thinking stays on, and the owner decides again.
- Reason (owner): the demo must be acceptable for Upwork clients: fast first words and precise answers. The cost of the runs and of the answers is not a limit.

### D-new-fixedv2-02: A new frozen test set `test-v2` for `fixed-v2`
- Status: ACCEPTED 2026-12-06 (owner, session 13). PLAN.md R-18.
- Fact: the test set of PLAN.md R-07 ran for `baseline` and `fixed` (R-08). It does not run again, so a later version has no clean test number on it.
- Decision:
  - `questions/test-v2.jsonl`: 40 new questions with the counts of R-07 (15 single, 10 trap, 8 multi, 7 unanswerable). The agent drafts them; the owner checks each question against its page. The validator applies with the rules of the first test set: no shared id, question text or topic with the dev set, and no question text of the first test set.
  - It is frozen (committed, tagged, hash recorded) before any pipeline runs on it and before the work on `fix8` starts (acceptance criterion 2 of PLAN.md: the test set is committed before any tuning). The chats that tune `fix8` and `fix9` do not read it.
  - `baseline`, `fixed` (`fixed-v1`) and `fixed-v2` each run exactly one time on `test-v2`. These three runs give the published numbers of `test-v2`. R-08 does not change for the first test set.
- Options: (a) this decision; (b) dev numbers only (no clean number: the prompts were tuned on dev); (c) a second run on the first test set (not permitted by R-08, and the failures of `fixed` were read).
- Weak points: the same team writes the questions, and the team read 3 failed answers of the first test set (handover 36 §5); the topics of `test-v2` are the topics of the first test set, with new questions.
- Test that can show it is wrong: the owner check finds a question that is the same as a dev question or a question of the first test set. Then it is replaced before the freeze.

### D-new-fixedv2-03: Targets for `fixed-v2`, written before the runs
- Status: ACCEPTED 2026-12-06 (owner, session 13: the agent's proposal).
- Decision: the selection on dev (3 runs, means) and the result on `test-v2` (one run) use these targets. They do not change after a run.

| Metric | Target |
| --- | --- |
| Correct score | 0.90 or more |
| False refusals (answerable questions) | 1 or fewer |
| Wrong-region answers (trap) | 0 |
| Correct refusals (unanswerable) | All |
| Faithfulness | 0.85 or more |
| First words in the app, p50 | 1.5 s or less |
| Full answer, p95 | 4 s or less |
| Mean cost for each answer | USD 0.01 or less |

- Weak point: the first-words time is measured in the app (one question at a time), not by the eval runner; the card of `fixed-v2` adds the measurement.

### D-new-fixedv1-14: Owner check of the 20 new dev questions: `d-trap-07` is dropped, the dev set has 34 questions
- Status: ACCEPTED 2026-12-07, owner (card RAG 3.10).
- Facts:
  - The owner checked each of the 20 new questions of D-new-fixedv1-10 on a review page (the question, the gold answer, the other-region note and the text of each gold section) [owner, 2026-12-07]. Verdicts: OK for d-single-06 to d-single-12, d-trap-05, d-trap-06, d-trap-08, d-trap-09, d-multi-04 to d-multi-07 and d-unanswerable-04 to d-unanswerable-07 (19); "CHANGE: drop" for d-trap-07 (1).
  - d-trap-07 (GB asker, a miscarriage at 10 weeks): the GB page gives the cases that the leave covers (a child under 18, a stillbirth after 24 weeks) and does not name a miscarriage. The gold answer "No" comes only from that list (the weak point of D-new-fixedv1-10).
  - In the 3 `fix7` dev runs, the judge marked the answer to d-trap-07 correct 3 times. The correct score of `fix7` on dev without d-trap-07 is 0.815, 0.852 and 0.870 (mean 0.846); with it, 0.821, 0.857 and 0.875 (mean 0.851) [run, agent calculation from `results/fix7/dev/scores.jsonl` and the 2 `superseded/` runs, 2026-12-07; score = (correct + 0.5 × partial) / answerable].
- Decision:
  - Remove d-trap-07 from `questions/dev.jsonl`. Its id is not used again. `PLAN_COUNTS["dev"]` = 12 single, 8 trap, 7 multi, 7 unanswerable (34 questions, 27 answerable).
  - 1 of the 20 questions changed. This is less than the limit of 5 of D-new-fixedv1-10, so the dev runs of card RAG 7.8 do not run again.
  - The results of the 35-question runs (`eval/ablation.md` §2.8 and §2.9) stay as the record. They are not comparable with runs on the 34 questions.
  - `fixed-v2` (D-new-fixedv2-01) is measured on the 34 dev questions. This replaces "the 35 dev questions" of D-new-fixedv2-01. Card RAG 12.4 gives the reference numbers of `fixed` on the 34 questions before the `fix8` rows.
- Options: (a) drop the question (the owner's verdict); (b) change the gold answer to a hedged answer (the page does not support a hedge either); (c) replace it with a new GB trap question (35 questions again; it needs a new owner check).
- Weak points: the dev trap group has 8 questions (3 with a GB asker), so one trap answer changes the trap score more than before; the dev numbers before and after this change are not on the same set.
- Test that can show it is wrong: `make validate-questions SETS="dev test" COMPLETE=1` (T-fixedv1-06).

### D-new-fixedv2-05: `test-v2`: owner check and freeze (card RAG 12.2)
- Status: ACCEPTED 2026-12-07, owner (card RAG 12.2).
- Facts:
  - The agent drafted 40 questions on the 13 topics of the first test set (15 single, 10 trap, 8 multi, 7 unanswerable; 5 GB and 5 NI trap askers) from `corpus-v1` [run, agent, 2026-12-07]. Each single question uses a fact that is in one section only. Each unanswerable question has its corpus search in `notes`. 4 traps use a gold section that is also a gold section of the first test set, with a different question and fact (v-trap-01, v-trap-02, v-trap-07, v-trap-09).
  - The owner checked each question on a review page (the question, the gold answer, the text of each gold section, the other-region passage of each trap) [owner, 2026-12-07]: 38 OK; "CHANGE: drop" for v-trap-04 (St Andrew's Day: no NI page lists the bank holiday dates, so the NI note rests on data/topics.csv only) and v-unanswerable-05 (dentist appointment: near a covered case of time off for dependants).
  - The counts of D-new-fixedv2-02 need 10 traps (5 GB askers) and 7 unanswerable questions, so the agent wrote 2 replacements of the same kind and asker region: v-trap-11 (GB: decision on a flexible working request within 2 months; NI note: meeting within 28 days, decision within 14 days of it) and v-unanswerable-08 (NI: pay for a day of snow). The owner checked them: OK. The dropped ids are not used again.
  - `make validate-questions SETS="dev test test-v2" COMPLETE=1` passes [run, `logs/commands/223-check.txt`, 2026-12-07].
- Decision: `questions/test-v2.jsonl` is frozen: committed, tag `test-v2-frozen`, SHA-256 `e05d4578050438daff0c1d9ebfbfe3b94a78200c42fb96bbc819a3f14fddf4f9` in `eval/frozen-test-v2.sha256` (T-questions-18 compares it in CI). A change after the freeze needs a new tag and a logged reason (brief §5.7). The chats of cards RAG 12.4 and 12.5 do not read the file.
- Options: (a) 2 replacements (this decision); (b) 38 questions with new counts (a change of D-new-fixedv2-02).
- Weak points: 4 of the 10 traps are on flexible working; the questions were written by the agent that also read 3 failed answers of the first test set (D-new-fixedv2-02); one person checked them.
- Test that can show it is wrong: the one run of `fixed` on `test-v2` (card RAG 12.6) gives a gold answer that the page does not support; then the error is logged and the result is reported with it, because the set does not change after the freeze.

### D-new-fixedv2-06: `fix8` is selected by an offline retrieval sweep; no setting passed, so `fix8` makes no change (card RAG 12.4)
- Status: ACCEPTED 2026-12-07, decided by the agent at the owner's request, 2026-12-07 (owner: "you tell me"). The selection rule was written before the sweep ran (session 14 chat, `logs/commands/225-sweep.py`, function `select`).
- Facts:
  - The retrieval of `fixed` gives the same top 8 in each run; only the answer and the judge vary [run, the 3 `fix7` dev runs and the 3 `fixed` dev runs, 2026-12-06 and 2026-12-07].
  - Reference: `fixed` on the 34 dev questions, mean of 3 runs: correct 0.883, faithfulness 0.869, 1 false refusal in each run (`d-single-07`), wrong region 1 in 24, p50 / p95 6,194 / 9,676 ms [run, `eval/ablation.md` §2.10].
  - The sweep reproduced the `fixed` top 8 for all 34 questions, then scored 20 settings of `page_cap` and a section-title fusion list. Each changed setting loses a gold section that `fixed` finds; the best (cap 4, title vector 0.5) gains `d-single-07` and loses one of the 2 gold sections of `d-trap-08` [run, `logs/commands/225-sweep.txt`].
- Decision:
  - Selection rule: a setting must lose no section hit and no "all gold sections" of `fixed`; then the most "all gold sections", the most section hits, the lowest sum of first-gold ranks; then the simplest setting. Result: `fixed`.
  - `fix8` makes no retrieval change. There is no `config/fix8.yaml`, no `fix8` code and no paid `fix8` run (they would repeat `fixed`). The `fix8` row in `eval/ablation.md` (§1, §2.10) gives the sweep. Card RAG 12.4 "Done when" changes from "3 fix8 dev runs" to "the sweep and the keep-or-drop are in eval/ablation.md".
  - `fix9a` and `fix9b` (card RAG 12.5) start from `fixed`.
- Options: (a) this decision; (b) 3 paid dev runs of the best rejected setting, as an exploratory row (about USD 0.85; it needs the cap and the title list in `src/ragdemo/retrieve/`); (c) a new selection rule after the sweep (dropped: a rule changed after the results is not a test).
- Weak points: the sweep measures the retrieval only, not the answers; 27 answerable questions; the gain of the best setting (`d-single-07`, a refusal 3 times) is one answer in each run, and its loss (`d-trap-08`) may not change the answer.
- Test that can show it is wrong: in the `test-v2` run of `fixed` (card RAG 12.6), more than 2 answerable questions miss their gold section because one page fills the top 8. Then this is a known limit in `docs/limits.md`. It is not tuned on `test-v2`, because the set is spent after its one run.

### D-new-fixedv2-07: The scope of `fixed-v2` grows by 5 items (session 14)
- Status: ACCEPTED 2026-12-07 (owner, session 14, after handover 40: "I agree"). The items were proposed by the agent.
- Facts:
  - The answer call is 99.6% to 99.7% of the time of a question, and about 80% of its output is thinking [run, `eval/ablation.md` §2.10, `logs/commands/225-latency.txt`].
  - `fix6` stopped on a reply with `refused` true and an answer that is not the refusal sentence [run, `eval/ablation.md` §2.7]. A model with no thinking can give the same reply.
  - The eval runner measures the full answer only. The first-words time (target p50 1.5 s, D-new-fixedv2-03) was measured one time in the app (T-stream-06: 4.5 s).
  - The app loads the index and makes the API clients again for each request (L-app-04: the sources of a new question after 2.7 s).
  - 1 of 27 answerable dev questions (`d-single-07`, "next shift" against "Daily rest - a break between working days") is lost to the retrieval; the sweep of D-new-fixedv2-06 found no page cap or title list that fixes it with no loss.
  - Request forms [verified, platform.claude.com/docs/en/build-with-claude/thinking, 2026-12-07]: Claude Haiku 5.5 accepts `thinking: {type: "disabled"}` at effort `high` or lower; Claude Sonnet 5.5 rejects `disabled` and accepts `thinking: {type: "between_tools"}` (no thinking before the reply) at effort `high` or lower. Claude Sonnet 5.5 costs USD 2 input and USD 10 output for 1 million tokens, with no long-context price [verified, platform.claude.com/docs/en/about-claude/pricing, 2026-12-07]. Notes: `docs/research/no-thinking.md`.
- Decision:
  - **A.** `fix9a` and `fix9b` (card RAG 12.5) turn the thinking off as D-new-fixedv2-01 says. They start from `fixed` (`fix8` = `fixed`, D-new-fixedv2-06).
  - **B.** The grounded answer format of `fix9a` and `fix9b` has no `refused` field. The reply is `{"answer": <text>}`. A refusal is the exact refusal sentence (R-02); `refused` in the result of `answer()` (§2.2) comes from the text, as for the baseline.
  - **C.** The eval runner gets each answer through the stream path of the app (`answer_stream()`, R-17) and measures the time to the first text piece. The results table gives its p50 and p95. Target: p50 1.5 s (D-new-fixedv2-03).
  - **D.** Card RAG 12.3: the app builds each version one time (the index and the API clients, which keep their connections open).
  - **E.** New card RAG 12.8, `fix10` "contextual chunks": at index time a model writes, for each chunk, a short line of plain-language questions that the chunk answers. The line is used for the embedding and the BM25 search only; the answer model and the sources keep the original chunk text. It is selected first by the offline sweep (the method of `logs/commands/225-sweep.py`, the no-loss rule of D-new-fixedv2-06), then by 3 paid dev runs. The final selection of `fixed-v2`, `config/fixed-v2.yaml` and the tag `fixed-v2` move from card RAG 12.5 to card RAG 12.8. Card RAG 12.6 runs after card RAG 12.8.
- Dropped in session 14, with the reasons:
  - Rewriting the question at question time: it adds 0.5 to 1 s to each question.
  - A reranker service: a new provider and key; the retrieval already finds a gold section for 26 of 27 answerable dev questions.
  - A prompt rule written for the 2 dev failures on Sunday work: it is tuning to the dev set.
  - The whole corpus in the prompt: slower, and it works against what the demo sells (retrieval that finds the right passage).
  - A check call after the answer: 1 to 2 s more, and it changes text that the app already streamed (as in D-new-fixedv2-01 option C).
- Options for item B: (a) no `refused` field (this decision); (b) keep the field and accept a reply whose `refused` value does not agree with the text (a silent fallback, RULES.md §7); (c) keep the field and the stop (the `fix6` risk stays).
- Options for item C: (a) the runner uses `answer_stream()` for each version (this decision); (b) a separate first-words script over some questions (a second measurement path); (c) measure in the app only (one question at a time, no p95).
- Weak points:
  - `fix9a` and `fix9b` change two things at one time: the thinking and the reply format (item B). The ablation row cannot separate them.
  - Item C changes the measured path of D-new-app-07 for the eval: the eval now uses the request of the app (`stream=True`). `answer()`, `/ask` and the command line do not change. T-stream-05 shows that the two paths give the same result.
  - The eval questions have their embedding in the cache, so the first-words time of the eval does not include the embedding call of a new question (about 0.3 s, `eval/ablation.md` §2.5) or the build of the app (card RAG 12.3).
  - Item E adds an index-time model call for each chunk and a new chunk format.
- Test that can show it is wrong: B: in a `fix9` dev run, more than 1 unanswerable question gets a refusal that is not the exact sentence (the judge label `refused` or `hedged`, `refused` false in the result). C: the first-words p50 of the eval and of the app (T-stream-06 after card RAG 12.3) differ by more than 0.5 s for the same version.

### D-new-fixedv2-09: `fix9b` is the `fix9` candidate for card RAG 12.8; `fix9a` is dropped (card RAG 12.5)
- Status: ACCEPTED 2026-12-07, owner (session 15: "fix9b forward"). The options were proposed by the agent.
- Facts (means of 3 dev runs, 34 questions; `eval/ablation.md` §2.11):
  - `fix9b` (Sonnet 5.5, thinking `between_tools`): correct 0.889, faithfulness 0.840 (0.839 to 0.842), 0 wrong-region answers in 24, exact refusal sentence for each unanswerable question in each run, first words p50 1,139 ms, full answer p95 4,097 ms (3,890 to 4,317), USD 0.007701 for each question [run].
  - `fix9a` (Haiku 5.5, thinking `disabled`): correct 0.833, faithfulness 0.764, 2 of 7 unanswerable questions with a refusal in other words in each run, first words p50 1,286 ms, full answer p95 3,048 ms, USD 0.000382 [run].
  - `fixed` (thinking on): correct 0.883, faithfulness 0.869, first words about 4.5 s in the app, full answer p95 9,676 ms, USD 0.000822 [run, §2.10].
  - The test of D-new-fixedv2-01 holds: no candidate reaches a correct score of 0.90 and a faithfulness of 0.85. That decision says "then the thinking stays on, and the owner decides again". The owner decides here.
  - The test of D-new-fixedv2-07 item B holds for `fix9a` (2 refusals in other words in each run) and not for `fix9b` (0 in each run).
- Decision:
  - `fix9b` goes on to card RAG 12.8: `fix10` (contextual chunks) starts from `config/fix9b.yaml`, and the final selection of `fixed-v2` is made there (D-new-fixedv2-07 item E).
  - `fix9a` is dropped: faithfulness about 0.10 below `fixed` with no overlap of the runs, and R-02 does not hold. Its config and runs stay as the record.
  - Handover 41 §4 item 1 (refusals in other words): no `grounded-v5`. The refusals in other words come from Haiku 5.5 with no thinking; with Sonnet 5.5 the reply with no `refused` field keeps R-02. Item B stays as it is.
- Options: (a) `fix9b` goes on (this decision; it replaces the fallback of D-new-fixedv2-01 for `fixed-v2`); (b) keep `fixed` with thinking on, as D-new-fixedv2-01 says (quality as now; the speed targets are not met: first words about 4.5 s, full answer p95 9.7 s); (c) `fix9a` with `grounded-v5` and 3 new runs (low cost and fast, but faithfulness is far below the target).
- Weak points: `fix9b` misses 3 targets by a small amount (correct by 0.011, faithfulness by 0.010, full answer p95 by 0.1 s); faithfulness is lower than `fixed` by about 0.03 with no overlap of the runs; the cost is 9.4 times `fixed`; `fix10` changes the search only, so it may not close the faithfulness gap.
- Test that can show it is wrong: the 3 dev runs of the `fix10` candidate in card RAG 12.8 give a mean faithfulness below 0.85 and a correct score below 0.90 again. Then the owner decides between the speed of `fix9b` and the quality of `fixed` for `fixed-v2`, before the tag.

### D-new-fixedv2-10: `fix10`: a search line for each chunk, used in the keyword search only (card RAG 12.8)
- Status: ACCEPTED 2026-12-08. The owner decided the model of the lines (Claude Haiku 5.5) and to commit the lines to the repository (session 17: "Haiku 5.5", "Commit them"). The agent decided the design (easy to reverse, the owner can change it in the diff) and `context_use` by the selection rule of D-new-fixedv2-06, written before the sweep.
- Facts:
  - 1 of 27 answerable dev questions (`d-single-07`, "next shift" against "Daily rest - a break between working days") is lost to the retrieval in each run of `fixed`, `fix9a` and `fix9b`: its gold section is at rank 10 [run, `eval/ablation.md` §2.10].
  - The lines: `make context VERSION=fix10` wrote 437 lines with Claude Haiku 5.5 (thinking disabled, the whole page as context, `prompts/context.txt`): 1,466,787 input and 46,696 output tokens, USD 0.170027; a line has 42 to 119 tokens (mean 75), 4 or 5 questions [run, `logs/commands/242-context.txt`, `242-sweep.txt`, 2026-12-08].
  - The sweep (`logs/commands/242-sweep.py`, the code of the project, no answer call) reproduced the `fixed` top 8 for all 34 dev questions, then scored `context_use` off / keyword / vector / both on the 27 answerable questions [run, `242-sweep.txt`, 2026-12-08]:

| `context_use` | Section hit | All gold sections | Sum of first-gold ranks | Gains | Losses |
| --- | --- | --- | --- | --- | --- |
| off (= `fixed`) | 26 | 24 | 61 | — | — |
| keyword | 27 | 25 | 48 | d-single-07 (rank 10 → 2) | — |
| vector | 26 | 23 | 59 | — | d-trap-08 |
| both | 27 | 25 | 51 | d-single-07 | — |

- Decision:
  - At index time, Claude Haiku 5.5 writes for each chunk one line of 3 to 5 plain questions that the chunk answers (`ragdemo.index.context`, `make context`, ARCHITECTURE.md §2.40). The lines are in `data/context/claude-haiku-5-5.jsonl` (committed), keyed by the sha256 of the chunk text and of the prompt.
  - `fix10` = `fix9b` + `context_model: claude-haiku-5-5`, `context_use: keyword`, `context_max_tokens: 300`. The keyword index (BM25) holds the chunk text and its line; the vectors, the answer model and the sources use the chunk text only.
  - `context_use: keyword` is the result of the selection rule of D-new-fixedv2-06 (no loss against `fixed`; then the most "all gold sections", the most section hits, the lowest rank sum; then the simplest setting).
  - Keep rule of `fix10`, written before its paid runs (card RAG 12.8): 3 dev runs of `fix9b` and 3 of `fix10` on the same day. `fix10` is dropped when (a) no metric is better than `fix9b` (correct score, faithfulness, false refusals, wrong-region answers; means of 3 runs), or (b) its correct answers (correct + 0.5 × partial, sum of 3 runs, 81 answers) are 3 or more lower, or (c) its mean faithfulness is more than 0.02 lower, or (d) a run has a wrong-region answer more than the `fix9b` runs or an unanswerable question with no exact refusal sentence.
  - Selection of `fixed-v2`, written before the paid runs: the kept candidate (`fix10`, else `fix9b`) is `fixed-v2` when its dev means meet all the targets of D-new-fixedv2-03. Else the owner decides between that candidate and `fixed` before `config/fixed-v2.yaml` and the tag (owner, session 17: "decide after the numbers").
- Options: (a) lines in the keyword search only (this decision); (b) in both searches (the same hits, rank sum 51 against 48); (c) in the vectors only (loses `d-trap-08`); (d) no lines (`fix10` dropped); (e) lines that are not committed (each clone writes other lines, so a fresh clone cannot give the measured retrieval).
- Weak points: the sweep measures the retrieval only, and its gain is one dev question; the keyword search changes the top 8 of each question (the order and some chunks), so an answer can change for a question that the sweep scores the same; the lines are model text in the public repository (questions only, from the OGL corpus, ATTRIBUTION.md); a new chunk or a new prompt needs `make context` (USD 0.17 for all chunks) before `make index`.
- Test that can show it is wrong: the keep rule above drops `fix10` in its 3 dev runs; or, on `test-v2` (card RAG 12.6), a question loses its gold section because a search line of another chunk matches its words.

### D-new-fixedv2-11: `fixed-v2` = `fix10` (card RAG 12.8)
- Status: ACCEPTED 2026-12-08 (owner, session 17: "fix10").
- Facts (`eval/ablation.md` §2.12; 3 dev runs of each version on 2026-12-08):
  - The keep rule of D-new-fixedv2-10 keeps `fix10`: correct score 0.950 against 0.858 for `fix9b`, false refusals 0 against 1 in each run, faithfulness 0.847 against 0.843, no wrong-region answer, 7/7 exact refusals in each run [run].
  - `fix10` meets each target of D-new-fixedv2-03 except faithfulness: 0.847 (runs 0.851, 0.853, 0.838) against 0.85 [run].
  - `fixed` (§2.10) meets faithfulness (0.869) and misses the correct score (0.883), the full-answer p95 (9,676 ms) and the first words (about 4,500 ms in the app) [run].
- Decision: `fixed-v2` has the values of `fix10` (`config/fixed-v2.yaml`, T-fix10-12). Tag `fixed-v2` on the merge commit of this card, before the one `test-v2` run (card RAG 12.6). The README and the result of card RAG 12.6 say that the dev faithfulness is 0.003 below its target.
- Options: (a) `fix10` (this decision); (b) `fixed` (the faithfulness target, but 3 targets missed and about 2.5 times slower); (c) no `fixed-v2` yet, another change for the faithfulness first (new paid runs).
- Weak points: the faithfulness target is missed on dev; the correct score of `fix10` comes from 3 runs on one day, and the `fix9b` runs of the same day are lower than its runs of the day before, so a part of the gain can be noise; the dev set was used for the tuning, so only `test-v2` gives a clean number.
- Test that can show it is wrong: on `test-v2` (card RAG 12.6), `fixed-v2` has a lower correct score than `fixed`, or a faithfulness below 0.80.

### D-new-testv2-01: The three `test-v2` runs use the code of card RAG 12.6 with the config of each tag
- Status: PROPOSED 2026-12-09, decided by the agent for the second contributor (the owner gave card RAG 12.6 to the second contributor with handover 44). The owner accepts or changes it.
- Facts:
  - The code at the tags `baseline-v1` (`325e8fe`) and `fixed-v1` (`1c6ed61`) has no `test-v2` in `src/ragdemo/eval/questions.py` and no `answer_stream()` in the runner [run, `git show <tag>:<file>`, 2026-12-09]. So these versions cannot run on `test-v2` with the code of their tag.
  - `config/baseline.yaml` at `baseline-v1`, `config/fixed.yaml` at `fixed-v1`, and `config/fixed-v2.yaml` and `data/context/` at `fixed-v2` are equal to the files of `main` `d6d87e9` [run, `git diff --quiet <tag> HEAD -- <files>`, 2026-12-09]. The prompts of `baseline` and `fixed` did not change after their tags.
  - The `fixed` reference numbers on dev (`eval/ablation.md` §2.10) and the `fix9b`/`fix10` selection come from the newer code (stream path, D-new-fixedv2-07 item C) [run].
- Decision: the runner of card RAG 12.6 runs each version on `test-v2` with the code of the branch, and refuses the run when `config/<version>.yaml` is not, byte for byte, the file of the tag of the version (`baseline-v1`, `fixed-v1`, `fixed-v2`). `run.json` gives the commit of the run.
- Options: (a) this decision; (b) put the `test-v2` code into a copy of each old tag and run there (code that is in no commit of `main`, and the first-words time is not measured there); (c) run only `fixed-v2` on `test-v2` (a change of D-new-fixedv2-02).
- Weak points: the answers of `baseline` and `fixed` go through code that is newer than their tags (the stream path and the settings of D-new-fixedv2-07); the check compares the config file only, not the prompt and code files.
- Test that can show it is wrong: the `fixed` correct score on `test-v2` is below the spread of its 3 dev runs (0.852 to 0.907, `eval/ablation.md` §2.10) by more than 1 answer of 33, or `fixed` gives a reply that the runner or the contract refuses; then the code difference is checked as a cause before the numbers are published.

## Easy to reverse
- D-new-setup-08: `make` is the command entry point. `check.sh` (from the CI setup) calls the `make` targets. Replaced 2026-11-28 by D-new-ci-09.
- D-new-setup-09: Fact labels are [verified], [reported], [run], [unknown], with a source and a date.
- D-new-setup-11: Settings libraries: pydantic 2 (MIT), PyYAML (MIT), python-dotenv (BSD-3-Clause). Build backend: uv_build (MIT OR Apache-2.0). Dev tools: pytest (MIT), ruff (MIT). Versions pinned in `pyproject.toml`; licences checked on PyPI, 2026-11-27.
- D-new-setup-12: `config/fixed.yaml` starts with the baseline values. Milestone 7 changes them.
- D-new-setup-13: `make` targets of later milestones exist now and stop with "not implemented yet".
- D-new-ci-03: Dev tool pre-commit 4.7.0 (MIT), pinned in `pyproject.toml`. New locked packages: cfgv (MIT), distlib (PSF-2.0), filelock (MIT), identify (MIT), nodeenv (BSD; PyPI gives only the classifier "BSD License"), platformdirs (MIT), python-discovery (MIT), virtualenv (MIT). Licences checked on PyPI, 2026-11-27.
- D-new-ci-04: The pre-commit ruff hooks are `local` hooks that call `uv run --locked ruff`, so they use the ruff version of `uv.lock` (no second pin).
- D-new-ci-05: Test levels are the pytest markers `model` and `sim` (`--strict-markers`). The unit level is each test without these markers.
- D-new-ci-06: `test-results/` is git-ignored. The pull request text names the result file. The reviewer can ask for it.
- D-new-ci-07: ruff keeps its default rules. No `[tool.ruff]` section.
- D-new-ci-09: `tools/check.py` is the command entry point for checks. The `make` targets `install`, `test` and `lint` are optional shortcuts that call uv directly. Replaces D-new-setup-08.
- D-new-ci-10: `check.py` stops at the first step that fails and exits with the exit code of that step. pytest exit code 5 ("no tests collected") stays 5.
- D-new-ci-11: The company workflow installs uv with the official installer at a pinned version (`UV_VERSION: 0.13.10` in `company-check.yml`), in a `run` step, the same way as gitleaks. It does not use `astral-sh/setup-uv`, because the organisation Actions policy blocks actions from other owners. A repository that needs a newer uv asks for a new `UV_VERSION`.
- D-new-topics-01: `data/topics.csv` has one row for each topic. A topic name is short and lowercase, with a space between words. A cell with more than one URL uses `;` between URLs, with no spaces. GB URLs start with `https://www.gov.uk/`. NI URLs start with `https://www.nidirect.gov.uk/`.
- D-new-topics-02: The `difference` value is `same`, or the NI rule and then the GB rule: `NI: <rule>; GB: <rule>`. Amounts use the form `783 GBP`. Each value comes from the two pages of the topic, read on 2026-11-29. Two values have weak support. Sick pay: the nidirect pages give no rate and link to GOV.UK. Bank holidays: the GB rule is for England and Wales; Scotland has different bank holidays (write this in the question `notes`).
- D-new-fetcher-03: The fetcher parameters are in `config/ingest.yaml` (ARCHITECTURE.md §5.1). The fetcher does not use `settings.load()`, so it needs no API keys.
- D-new-fetcher-04: The slug is the last segment of the URL path (lowercase words and `-`). Two different URLs with the same slug in one region stop the run.
- D-new-fetcher-05: The fetcher uses `urllib` from the Python standard library (no new dependency, no licence check). It does not follow a redirect.
- D-new-fetcher-06: Each page has a `<slug>.meta.json` file next to its raw files, with `fetched_at`, the tries and the `sha256` of each file. The fetcher does not write `data/manifest.csv`.
- D-new-fetcher-07: The fetcher unit tests use small hand-made samples and a fake HTTP function. Only the `urllib_get` tests use an HTTP server on `127.0.0.1`.
- D-new-parser-01: The parser unit tests use small hand-made samples with the structure of the real pages (GOV.UK Content API JSON and nidirect HTML) and our own text. No real page text in `tests/` (`tests/` is public; nidirect pages hold site-wide text and contact details). Handover 10, open question 3 (agent, 2026-12-01; the owner did not veto).
- D-new-parser-05: The parser uses `html.parser` from the Python standard library (no new dependency, no licence check).
- D-new-parser-06: A section with no text stays in the processed file, so that the order of the headings stays complete. `h4` to `h6` are lines of text. A table row is `cell | cell`.
- D-new-parser-07: Licence check (card RAG 2.5): GOV.UK says "All content is available under the Open Government Licence v3.0, except where otherwise stated" [verified, gov.uk footer, 2026-12-01]. nidirect says that its material is Crown copyright and can be used under the Open Government Licence; third-party rights, logos and images are not included [verified, nidirect.gov.uk/articles/crown-copyright, 2026-12-01]. The parser sets `licence` `OGL-UK-3.0` and stops when the main content of a page has `©` or the word "copyright" (an "otherwise stated" mark). No page of the 44 has one [run, L-parse-01: the parse of the 44 pages does not stop, 2026-12-01].
- D-new-parser-08: RAG 2.6 writes `data/manifest.csv` from the `.meta.json` files and the processed files. Handover 10, open question 6 (owner, ACCEPTED 2026-12-01).
- D-new-parser-09: One copy of each shared helper (code review of pull request #7; replaces the `load_config` copy of handover 10, question 7). `src/ragdemo/files.py` (repository root, `sha256`, `write_atomic`, `parse_json`, `read_yaml_model`), `src/ragdemo/command.py` (`run_command`) and `src/ragdemo/ingest/raw.py` (the raw page store: `save_page`, `load_page`, `Region`). The settings loader, the fetcher, the parser, `tools/check.py` and the tests use them. ARCHITECTURE.md §2.5.
- D-new-parser-10: The parser also removes the nidirect section "Useful links" (one external link on `redundancy-pay`), as related content (card RAG 2.4; code review of pull request #7).
- D-new-corpus-03: Words per topic (RAG 2.6 statistics; handover 11, open question 3): a page counts in each topic that lists its URL, and each region is counted separately. A URL listed two times in one topic counts one time. ARCHITECTURE.md §2.6.
- D-new-corpus-04: One reader of `data/topics.csv`: `load_topics` in `src/ragdemo/ingest/topics.py` (ARCHITECTURE.md §2.5). The fetcher and the manifest writer use it (D-new-parser-09: one copy of each helper). The fetcher now also needs the `topic` column; its error texts keep the same form (`fetch: topics.csv: column not found: …`).
- D-new-corpus-05: The manifest writer is a separate command (`python -m ragdemo.ingest.manifest`), made as an isolated component (RULES.md §6) in a separate folder with only `files.py`, `command.py`, `raw.py`, `topics.py`, the contract and its tests. `make ingest` runs fetch, parse and manifest in this order.
- D-new-corpus-06: The project README replaces the template README. It gives the corpus statistics of `corpus-v1` (card RAG 2.6) and the attribution statement (R-11, card RAG 2.5). The full README comes in RAG 10.2.
- D-new-libraries-04: The chunker counts tokens with tiktoken 0.14.0 (MIT) and the `cl100k_base` encoding, the encoding of `text-embedding-3-small` [verified, `tiktoken/model.py` at 0.14.0, 2026-12-02]. Card RAG 4.2 adds the dependency. Open question for the owner (card RAG 4.2): the first use of tiktoken downloads the encoding file [verified, `tiktoken/load.py` at 0.14.0, 2026-12-02], and the unit tests of the chunker run in CI. The download is not an API call (RULES.md §5.6), but it makes CI need the network. Owner answer, 2026-12-02: accepted. Do not commit the encoding file (its licence is not clear). If CI fails two times because of the download, the chunker takes the token counter as a parameter and the unit tests use a simple counter.
- D-new-libraries-05: Each library goes into `pyproject.toml` in the card that uses it (4.2, 4.3, 4.4, milestone 5), not in RAG 4.1. RAG 4.1 adds only the "Tools and licences" table to the README. The card that adds a library also checks the licence of each new package in `uv.lock` (as D-new-ci-03 did).
- D-new-libraries-06: The `openai` and `anthropic` SDK clients retry 2 times by default [verified, `_constants.py` of each SDK, 2026-12-02], and Ragas retries 10 times by default [verified, `run_config.py` at v0.4.4, 2026-12-02]. RULES.md §7 permits no automatic retry. The cards that make these clients (4.3, 4.4, milestone 5) add the retry values as parameters (RULES.md §7): 0 retries for each SDK client, 1 attempt for Ragas.
- D-new-call-log-01: The call log (card RAG 4.7) is one module, `src/ragdemo/costs.py`, made as an isolated component (RULES.md §6) in a separate folder with only `files.py`, `command.py`, the contract and its tests, run with `uv run --no-project` (the main program was not installed there). The prices are in `config/prices.yaml` with the check date (ARCHITECTURE.md §5.2). No log file means 0 calls and USD 0. Above `price_input_limit_tokens` the provider price for large prompts applies to the full call, so a paid call is never lost from the log (code review: a stop with an error came after the provider had charged for the call). A `CallLog` logs the prices when it is made (RULES.md §7). The callers of cards 4.3 to 4.6 call `CallLog.record` one time for each API call.
- D-new-review-01 (owner, 2026-12-02): licence sources in the README table (R-12). PyPI metadata [reported] is enough for development tools (pytest, ruff, pre-commit, uv_build). Runtime packages (pydantic, PyYAML, python-dotenv, numpy, tiktoken and each later one) need [verified] from the LICENSE file at the locked version; card RAG 4.2 fixes the existing rows. The card that first uses FTS5 adds CPython (PSF-2.0) and SQLite (public domain).
- D-new-review-02 (owner, 2026-12-02): the team total of the API spend comes from the provider dashboards (OpenAI project, Anthropic workspace `rag-demo`). No code. Each handover mail gives the `make costs` line.
- D-new-questions-02: The question validator (card RAG 3.1, ARCHITECTURE.md §2.8) is one module, `src/ragdemo/eval/questions.py`, made as an isolated component (RULES.md §6; the owner's one-time exception: in the chat of RAG 3.1, not a separate chat) in the folder `rag-question-validator` with only `files.py`, `command.py`, `ingest/raw.py`, `ingest/topics.py`, the contract, the test list and its tests, run with `uv run --no-project` (19 passed on the owner's laptop, 2026-12-02). Choices: (1) the count check permits a set in work (counts not above the plan); `--complete` asks for the exact plan counts and 5 GB and 5 NI trap askers, for card RAG 3.8; (2) a file with problems gives one error with all its problems, so the writer fixes them in one step; (3) the keys and types are strict (no extra key, `true` is not `"true"`); (4) `id` is `<d|t>-<kind>-NN`; (5) a `single` question has exactly 1 gold source (card RAG 3.3: one section of one page); (6) when `asker_region` is set, each gold source is in that region; (7) a gold source section must have text; (8) the processed files must have the `sha256` of `data/manifest.csv`, so the questions use only `corpus-v1`; (9) `load_topics` also gives the `difference` column (one reader of `data/topics.csv`, D-new-parser-09), so the trap rule can use it; (10) `load_corpus` is public, so the question cards can find the anchors and T-questions-15 can check the real corpus; (11) an `id` is unique in a set, and a question text (case and white space ignored) is unique in a set and in the two sets, so the same question cannot be in the development set and in the test set; (12) the plan counts are rules in the code, not parameters (RULES.md §7), because a change needs a change of `PLAN.md`; (13) the corpus index stops for a page in no topic and for a gold source that is two times in the corpus (code review: these were silent before).
- D-new-questions-03: The topics of each set (D-new-questions-01), chosen in the chat of RAG 3.1 because the 2 sample questions of `questions/dev.jsonl` use 2 development topics. Development: 4 topics with a difference (parental bereavement leave, discrimination at work, tribunal claims, sunday working) and 3 topics with no difference (rest breaks, time off for dependants, notice periods). Test: the other 13 topics, with the 7 topics with a difference (bank holidays, carer's leave, flexible working, parental leave, paternity leave, redundancy, unfair dismissal) and 6 topics with no difference (holiday entitlement, sick pay, maternity leave, minimum wage, working time limits, shared parental leave). Reason: each of the 7 test topics has one clear rule with a number, a date or a yes/no in each region, so a published trap answer is easy to check; the development topics are about procedures and bodies, which are good for tuning but harder to score. The validator does not hold these lists. It stops when a topic is in the two sets (D-new-questions-01), so a development question on a test topic is found when the two sets are checked together. Cards RAG 3.2 to 3.6 use these lists.
- D-new-questions-04: The development set (card RAG 3.2): 15 questions on the development topics of D-new-questions-03. Choices: (1) a gold answer states only the facts of its gold sections; the code review (sub-agents "standards-review" and "spec-review", 2026-12-02) checked each claim against the section text, and the fixes are in; (2) the 5 single questions have 3 GB askers and 2 NI askers, and each question names the town of the asker; (3) the 4 trap questions use the 4 development topics with a difference, one question for each topic, with 3 NI askers and 1 GB asker; (4) the `notes` of each unanswerable question give the search of `corpus-v1` that shows that the corpus does not answer it (the words and the date), for card RAG 3.6; (5) `d-multi-03` is a GB question on a topic with a difference. Its `notes` give the NI rule (Statutory Parental Bereavement Pay from the first day of employment, for a bereavement on or after 6 April 2026). It stays a `multi` question, because the plan has exactly 4 development trap questions.
- D-new-questions-05: The single questions of the test set (card RAG 3.3): 15 questions, 8 GB askers and 7 NI askers, on 10 of the 13 test topics (D-new-questions-03), one gold section for each question (no single question on bank holidays, carer's leave or flexible working). Choices: (1) a single question does not ask for the fact in the `difference` value of its topic (`data/topics.csv`), because the trap questions of card RAG 3.4 test those facts; (2) no single question on carer's leave (the GB page is the trap fact itself) or flexible working (the NI outcome section is a list, not a short exact answer); (3) when GB and NI give the same value (the minimum wage of 21 and over), only one region asks for it, so the two questions test different facts; (4) the gold answers are short: a number, a duration, or a yes/no with its condition (card RAG 3.3); (5) the fact of a single question is in only one section of the asker's region, so a retrieval of a different section is a real miss (code review: 3 questions had the same fact in a second section, and they were replaced). The `Makefile` default is now `SETS ?= dev test`, so the topic check between the sets (D-new-questions-01) runs at each `make validate-questions`.
- D-new-questions-06: The trap questions of the test set (card RAG 3.4): 10 questions, 5 GB askers and 5 NI askers, on the 7 test topics with a difference. Choices: (1) carer's leave, flexible working and unfair dismissal each get two questions (one GB asker, one NI asker); the other 4 topics get one question; (2) bank holidays get only a GB asker (`t-trap-01`), because the NI page `bank-holidays` gives no dates and no count; the NI rule (10 bank holidays and public holidays) is on the NI page `holiday-entitlements`, whose topic has no difference, so the validator refuses it as a trap gold source (D-new-questions-02); the NI rule is in the `notes`; (3) the gold answer of `t-trap-01` is the count of the 2027 dates of the GB section "England and Wales" (D-new-fetcher-02: the section text is our wording of the GOV.UK dates); (4) `t-trap-06` (NI carer's leave) has the gold answer "no statutory week of carer's leave", because the nidirect page lists carer's leave only as an arrangement that the employer might offer (D-new-topics-02: "NI: no statutory right"); this is the weakest gold answer of the set; (5) the `notes` give only what the corpus pages say: the rule of the other region and, for bank holidays, the note on Scotland (D-new-topics-02).
- D-new-questions-07: The multi questions of the test set (card RAG 3.5): 8 questions, 4 GB askers and 4 NI askers, each with exactly the 2 sections that its answer needs. Choices: (1) each question joins two different facts (for example, the eligibility and the weekly rate, or the age band and the weekly pay), and no single section of the same region gives both facts; (2) a gold answer can do simple arithmetic on the facts of its sections (for example, 6 x £600), and it shows the arithmetic; (3) the questions do not repeat a fact of a single or trap question of the test set; (4) the weekly rates (£194.32, £129) are also on pages of other benefits, but those pages answer a different question, so they are not gold sources.
- D-new-questions-08: The unanswerable questions of the test set (card RAG 3.6): 7 questions, 3 GB askers, 3 NI askers and 1 asker with no region (`asker_region` `null`: a worker in the Republic of Ireland). Choices: (1) each question is a plausible question of an employee: a country that the corpus does not cover, a subject that the corpus does not collect (covering tattoos at work, workplace pension enrolment, the temperature at work, the length of probation, a job reference, a payslip); (2) the `notes` give the search of `corpus-v1` (the words, the date, and where a word appears with a different meaning), for card RAG 3.6 "each confirmed absent by a corpus search"; the code review replaced a question on wedding leave, because the GB holiday guidance answers it in part; (3) no question repeats a subject of the 3 development unanswerable questions.
- D-new-questions-09: The freeze check of the test set (card RAG 3.8) is a small module `src/ragdemo/eval/frozen.py` with `check_frozen` and a command, made now, before the eval runner (milestone 5). Reason: the card asks that a changed `test.jsonl` stops the runner, and the runner does not exist yet; the runner calls `check_frozen` before each test run (ARCHITECTURE.md §2.10). `eval/frozen.sha256` is the output of `sha256sum`, so a person can also check it with `sha256sum -c eval/frozen.sha256`.
- D-new-questions-10: The spot-check (card RAG 3.7): the agent prints the sample with `make spot-check` (seed 20261202, written in `config/questions.yaml` in this chat before the sample command ran, logs 85 to 88; the git history alone cannot show this order, because the config and the sample are in one commit), compares each sampled question with the raw page of its gold sources in `data/raw/`, and writes `questions/spot-check.md`; the owner reads each line and confirms or changes it in the diff, because the spot-check is the check by a person (brief §8). Fixes go in before the freeze.
- D-new-chunker-01: The baseline chunker (card RAG 4.2, ARCHITECTURE.md §2.11) is one module, `src/ragdemo/index/chunk.py`, made as an isolated component (RULES.md §6) in the folder `rag-chunker` with only `chunk.py` and its tests, run with `uv run --no-project --with tiktoken==0.14.0 --with pytest==9.2.0` (7 passed on the contributor's laptop, 2026-12-02). The component had no import from `ragdemo` (RULES.md §6 step 3). The integration added `run`, `main` and `tokenizer` with the imports of `load_config` and `load_corpus`, and the integration tests T-chunk-08 to T-chunk-10. Choices: (1) the corpus comes from `load_corpus` (§2.8), the one reader with the `sha256` check of `corpus-v1`, not from a second reader; (2) the tokenizer comes from `tiktoken.encoding_for_model(embedding_model)`, so a change of the embedding model in the config also changes the token counts; (3) a chunk is cut at character offsets (`decode_with_offsets`), not decoded from its tokens, so a character that two tokens share (for example `£`) is not broken and no text is lost; (4) the chunks go to `data/index/<version>/chunks.jsonl`, git-ignored, because `make chunk` makes the same file again from `corpus-v1` and the config (card RAG 4.3 writes the index next to it); (5) `settings.load_config(version)` reads only the config, so the chunker needs no API key (`settings.load` uses it, no change for the callers of `load`); (6) `run_command` takes one error class or a tuple, so each error of the chunker keeps the name of its own module (`chunk:`, `settings:`, `questions:`); (7) a page with no text stops the run (no page is lost with no message); (8) the chunk id is `<page url>#chunk-NNN`. New runtime packages (tiktoken and its dependencies certifi, charset-normalizer, idna, regex, requests, urllib3): each licence was read in its LICENSE file at the locked version (D-new-libraries-05, D-new-review-01); certifi is MPL-2.0 (file-level copyleft: we do not change its files, so it puts no condition on our code).
- D-new-eval-03: The contract code is one small module, `src/ragdemo/contract.py`: `REFUSAL_TEXT`, `AnswerInputError`, `ContractError`, `check_answer_inputs`, `check_result` and `check_answer_function` (the contract check). It is not part of `pipeline.py`, so the runner, the app and the contract test can use it before the pipeline exists. `check_answer_function` is in the package, not in `tests/`, so each implementation can run the same check. The fake pipeline for the unit tests is `tests/fake_pipeline.py` (no model, no API call). The contract test of the real pipeline is a `model` test. It is skipped with a reason until `src/ragdemo/pipeline.py` exists.
- D-new-eval-04 (the owner's idea, 2026-12-02; the details are from the agent, and the owner can veto them in the diff): refusals in other words.
  - The refusal metric (card RAG 5.6) uses the judge label "refusal in effect" (yes or no) for each answer of each version. It gives the correct refusals (unanswerable questions) and the false refusals (answerable questions).
  - The `refused` flag gives a separate number: the share of refusals with the exact sentence (R-02).
  - The hand check (card RAG 5.9) labels "refusal in effect" for all 15 dev answers of each checked version, not only for the 10 sampled answers.
  - The reviewer does not see the judge labels first. The reviewer is a person, or a new agent chat with no other context of the work. It is not the chat that changes the fixes.
  - Hand labels are made on `dev` only. They do not give a published number. They check the judge (target: 80% agreement or more, brief §5.5). Published numbers come only from the judge labels of the two test runs (brief rule 3).
- D-new-eval-05: The runner (card RAG 5.1, ARCHITECTURE.md §2.12) is one module, `src/ragdemo/eval/runner.py`. Choices:
  1. `outputs.jsonl` is the cache of the runner: a saved id is not answered again (card RAG 5.1 "caches answers"). The pipeline keeps its own API cache (brief rule 7).
  2. Each line holds the raw `answer()` result. The metric cards (RAG 5.2 to 5.8) score the saved answers with no new answer call.
  3. A dev run also writes `run.json`. It refuses saved results from a different version, set, commit, config or question file. `changed_files` records uncommitted changes; the runner does not stop for them on `dev`.
  4. Only `baseline` and `fixed` run on the test set (R-08, brief rule 2). Another version stops before any `answer()` call.
  5. The runner gives the asker region of each question to `answer()` (R-04). The baseline does not use it.
  6. An API error is not caught. The run stops, the saved lines stay, and the next run continues (RULES.md §7).
  7. `make run` uses `VERSION ?= baseline` of the chunk target. `SET` has no default, so a test run is never a default. Only `FORCE=1` forces.
  8. The changed files come from `git status --porcelain -z`: no quoted paths, and both paths of a rename are checked (code review).
- D-new-baseline-01: The baseline pipeline (cards RAG 4.3 to 4.6, ARCHITECTURE.md §2.13 to §2.16) was made in one chat and on one branch (the contributor's one-time exception to RULES.md §9, handover 21). It was not made as isolated components in separate folders (RULES.md §6): each card uses the shared settings, call log and chunk record, so its tests import them, and the unit tests use fake SDK clients (`tests/fake_clients.py`) with no network. Choices:
  1. Card RAG 4.3 says "retry on rate limits with backoff". RULES.md §7 and D-new-libraries-06 permit no retry of a model API call. So each SDK client has `max_retries` 0 (`api_max_retries`, the config accepts only 0). A 429 stops the run with the error of the SDK; the cache keeps the vectors of the requests that were done, so the next `make index` continues.
  2. Card RAG 4.5 says "temperature 0". D-new-setup-10 replaces it with `answer_effort`; the request has no `temperature`.
  3. Card RAG 4.6 gives the default `version="baseline"|"fixed"`. D-new-eval-01 sets the default `"fixed"`. `config/fixed.yaml` has the baseline values until milestone 7, and `fixed` has its own index (`make chunk VERSION=fixed`, `make index VERSION=fixed`).
  4. New parameters (ARCHITECTURE.md §5): `embedding_batch_size` 100 (the OpenAI limits are 2,048 inputs and 300,000 tokens for each request [verified, docstring of `embeddings.create` in openai 3.62.2, 2026-12-03]; 100 chunks of 1,000 tokens or fewer fit both); `api_max_retries` 0; `api_timeout_seconds` 120 (the SDK default of 600 s would be a hidden timeout, RULES.md §7).
  5. The embedding cache is one `.npy` file for each text, keyed by `sha256(model + "\n" + text)`, in `cache/` (already git-ignored). The index writes `index.json` with the `sha256` of `chunks.jsonl`, so an index that is older than its chunks stops with an error and is not used by mistake.
  6. `search` is a method of `VectorIndex` (the index owns its vectors), so it is in `index/embed.py`; `retrieve/vector.py` has `VectorRetriever` (embed the question, then search). The commit of card RAG 4.3 has `search`, and the commit of card RAG 4.4 has the retriever and its tests.
  7. An answer with a `stop_reason` that is not `end_turn` is an error (D-new-setup-10), after the paid call is logged. A refusal of the model's safety system (`refusal`) is also an error, not an answer.
  8. The prompt file `prompts/baseline.txt` holds the system prompt (first paragraph) and the user template (`{context}`, `{question}`), so the prompt text is not in the code.
  9. New runtime packages (numpy 2.4.6, openai 3.62.2, anthropic 2.16.0 and their dependencies anyio, docstring-parser, h11, httpcore2, httpx2, jiter, opentelemetry-api, sniffio, truststore): each licence was read in its LICENSE file at the locked version (D-new-libraries-05, D-new-review-01). httpx2-jsfetch is only for Python in a web browser and is not installed. All three libraries are in the commit of card RAG 4.3, because `uv add` changed `uv.lock` one time.
  10. Card text that the code changes in form, not in result: `retrieve(question, k=4)` (card RAG 4.4) is `VectorRetriever(index, embedder).retrieve(question, count)`, because the answer needs the embed calls for `tokens` and `cost_usd`; the index files hold no list of chunk ids (card RAG 4.3), because the ids are in `chunks.jsonl` and `index.json` holds its `sha256`. Before the model tests, `tests/conftest.py` makes the chunks and the index of `baseline` and `fixed`, because T-contract-02 calls both versions. Code review (sub-agents "standards-review" and "spec-review") fixes: at most 3 constructor parameters (the config object, the cache folder as a class member), no abbreviations (`METADATA`, `count`), a strict `IndexMetadata`, one home for `chunks.jsonl` (`Chunk.FILE`), no `NaN` score, the command line through `run_command`, the answer text without white space at the start and the end. Kept, with reason: an SDK error is not caught in the command line (the owner's rule 8 of the RAG 4.6 mail, "do not catch an API error"; the traceback names the SDK and the cause); `search` stays a method of the index.
  11. Weak point: numpy 2.4.6 has no wheel for Python 3.15 on Windows, so uv built it from source on the contributor's laptop; numpy warns that this build is "experimental" [run, contributor's laptop, 2026-12-03]. `uv.lock` has numpy 2.4.6 wheels for Python 3.11 to 3.14 only [verified, `uv.lock`, 2026-12-03]. If CI also uses Python 3.15, it builds numpy from source too; the CI time of the pull request shows it. Test that can show this choice is wrong: a crash or a wrong vector in numpy on Python 3.15. Then the owner pins the project Python to 3.14 (`.python-version`).
- D-new-metrics-01: The retrieval hit metric (card RAG 5.4, ARCHITECTURE.md §2.17) and the score command (§2.18). Choices:
  1. Isolated component (RULES.md §6) in the folder `rag-eval-metrics` with only `CONTRACT.md`, `hit.py` and `test_hit.py`, and no import from `ragdemo`. The owner's one-time exception (2026-12-03): the component was made in the chat of session 5, not in a separate chat. 14 passed with `uv run --no-project` on the owner's laptop (log 125). The integration added `score.py`, `config/eval.yaml` and the contract test T-hit-11.
  2. Hit@4 definition (owner's choice, 2026-12-03, option "same rule for both versions"): a page hit maps the gold section to its page (`load_corpus`), so a GOV.UK guide part URL matches its page; a section hit is a page hit with a span of the gold section text of at least `section_hit_min_chars` characters in the chunk. The `section` key of a source is not used. Reason: the card text ("url, and section where chunks carry it") gives the baseline a URL-only score and the fixed version a section score, so the two numbers do not compare. Also, 4 of the 12 answerable dev questions have a gold source on a GOV.UK guide part, whose URL is not the URL of a baseline chunk: a plain URL compare scores a correct retrieval as a miss.
  3. `section_hit_min_chars` 200 is in `config/eval.yaml` (a new file for the evaluation parameters, the same for each version). On the baseline dev run, 100, 200 and 400 give the same result: 12 of 12 [run, agent workspace, 2026-12-03]. Test that can show it is wrong: in a later version, a chunk with only a common sentence of the gold section counts as a section hit, or a chunk with the gold fact does not.
  4. `scores.jsonl` has one line for each question with a key for each metric. The judge metrics (cards RAG 5.2, 5.3, 5.5 to 5.7) add their keys. Only a complete run is scored, and the outputs must have exactly the ids of the set.
  5. Finding for the plan: the baseline finds the gold pages and sections of each answerable dev question (hit@4 12 of 12), so hit@4 cannot show an improvement on the dev set. The baseline failures on dev are in the answers: other-region chunks in the context (11 of 12 answerable questions have at least one), a wrong-region answer, and answers to unanswerable questions from outside knowledge.
- D-new-metrics-02: The judge core (cards RAG 5.2, 5.6, 5.7; contract in `rag-eval-metrics/judge/CONTRACT.md`, ARCHITECTURE.md §2.19 after the integration).
  - Status: items 1 and 2 ACCEPTED 2026-12-03 (owner, session 5 chat). Items 3 to 8 are easy to reverse: decided by the agent, 2026-12-03; the owner can veto them in the diff.
  1. Owner: the judge core is an isolated component, made in a separate chat (RULES.md §6, no exception). The main chat integrates it.
  2. Owner: card RAG 5.9 uses hand labels of the owner on the dev answers (not an agent chat), made without the judge labels first.
  3. The refusal judge gives 3 labels: `refused`, `hedged`, `answered`. A correct refusal is `refused` only; `hedged` is a separate number. Reason: in the baseline dev run, d-unanswerable-02 and d-unanswerable-03 say that the documents do not cover the question and then answer from outside knowledge. A yes/no label hides this failure.
  4. The region judge gives 3 labels: `wrong_region`, `right_region`, `no_rule`. Reason: a refusal states no rule, and a yes/no label counts it as a correct region.
  5. The core takes the model call as an injected function `complete(system, user)`. The API client, the call log and the cache are in the main project. Reason: the component makes no API call in its tests and does not import `ragdemo` (RULES.md §6).
  6. The judge settings (`judge_model`, `judge_effort`, `judge_max_tokens`) move from the version configs to `config/eval.yaml` in the integration, with the new parameter `judge_reason_max_chars` (300). Reason: one judge for each version, so that the versions are measured in the same way (the same reason as `section_hit_min_chars`, D-new-metrics-01). Card RAG 5.2 "temperature 0" becomes `judge_effort` (D-new-setup-10).
  7. Integration (2026-12-03, easy to reverse, decided by the agent; the owner can veto it in the diff):
     - The judge client uses the OpenAI Responses API (`responses.create` with `instructions`, `input`, `reasoning.effort`, `max_output_tokens`). The `gpt-6-luna` model page lists the Responses API and Chat Completions, and the effort values none, low, medium, high, xhigh and max [verified, developers.openai.com/api/docs/models/gpt-6-luna, 2026-12-03]. A `status` that is not `completed` is an error, the same rule as `stop_reason` of the answer (D-new-setup-10). The model test T-judgeclient-08 shows if the request form is correct.
     - The judge has its own timeout `judge_timeout_seconds` (120) in `config/eval.yaml`, because `api_timeout_seconds` is a version parameter. `max_retries` is 0 in the code, not a parameter, because RULES.md §7 permits no other value.
     - The cache is `cache/judge/<sha256>.txt` with the key `[judge_model, judge_effort, system, user]` (the contract). `judge_max_tokens` is not in the key: it changes only whether a reply is complete, and an incomplete reply is not cached. A reply that the core refuses stays in the cache: a new score gives the same error at no cost, and the log names the file to delete. Weak point: a person must delete the file by hand.
     - `settings.api_key(name)` reads one key, so the score needs only `OPENAI_API_KEY` and no version config.
     - `scores.jsonl` gets `other_region_sources` for trap questions (card RAG 5.7) from the page match rule of §2.17 and the page region of `load_corpus`. A source on no page of the corpus stops the score.
  8. Code review (sub-agents "standards-review" and "spec-review", 2026-12-03) fixes: the score error of a judge error has no hint about the cache (the hint was wrong for a `JudgeClientError` and for an input error); one home for the page match rule (`hit.on_page`) and for the metric names (`JudgePrompts._fields`); a `Judge` type for the `complete` function and the prompts; the run parameter `judge_connector`; no abbreviations; the log gives the wrong-region rate (card RAG 5.7) and `none judged` in place of a mean or a rate of 0. Kept, with reason: the default `judge_reason_max_chars=300` of the core functions (it is in the contract of the component, and the score always gives the value from `config/eval.yaml`); `EvalConfig` stays in `score.py` and `judge_client.py` imports it only for type checking (a move is a larger change than the cycle); `settings.load` keeps its own key check, because its error names each missing key at one time; the region prompt rule for an asker region that is "not stated" stays (from the component chat; the validator requires an asker region on each trap question, so it does not apply to the question sets now).
- D-new-metrics-05: Grounding component (cards RAG 5.3, 5.5; ARCHITECTURE.md §2.20), points where the code differs from the component contract, accepted at integration 2026-12-03:
  1. The Ragas shim is an `openai.OpenAI` subclass with a fixed key and base URL that sends no request, because `instructor.from_openai` accepts only an OpenAI client.
  2. `faithfulness.py` sets `RAGAS_DO_NOT_TRACK` at import and imports `ragas` in the function (rule: the value is set before the first `ragas` import; no lint error E402).
  3. `citations.py` removes a list prefix (`- `, `* `, `+ `, `1. `, `1) `) before the sentence split, so that `1. ` is not a sentence and a claim does not start with `- `.
  4. A sentence with only the words "source(s)", "reference(s)" or "citation(s)" has no other words, so a line `Sources: [1] [2]` gives its markers to the sentence before it.
  5. A marker at the start of a sentence with other words belongs to that sentence.
- D-new-metrics-06: Integration of the grounding metrics in the score (ARCHITECTURE.md §2.18, §2.20), 2026-12-03:
  - The score gets a faithfulness scorer `scorer(question, answer, contexts)` from `faithfulness_connector(config)`, as it gets the judge from `judge_connector`, so the unit tests use a fake scorer and no Ragas run.
  - `faithfulness` has a `cause` key: a value `null` always says why ("no statements" or "no sources"; RULES.md §7, no silent value). An answer with no source gets no call.
  - The faithfulness cache key is the full request without the token limit (the judge cache keeps only its four inputs, because its request is built by our code; the Ragas request is built by Ragas).
  - The faithfulness calls have the call log purpose `judge` (the same model and price as the judge; `make costs` shows them together).
- D-new-metrics-08: Results table and comparison (card RAG 5.8; ARCHITECTURE.md §2.21), accepted at integration 2026-12-04:
  1. A labels row (`correctness_labels`, `refusal_labels_unanswerable`, `faithfulness_no_value`) has `value` `None` and its counts in `counts`.
  2. `whole` of `supported_citations` is the number of citations, so that `value` = `part` / `whole`.
  3. The `questions` row of a comparison has the delta text `—`.
  4. A comparison has a row for each metric and group that is not `—` on both sides; `none judged` on both sides has a row, so a reader sees a metric with no value in both runs.
  5. A percentile is rounded with Python `round()`.
  6. The sample files of the unit tests are copies in `tests/data/table/` (dev only, answer text cut, no source text), not `results/baseline/dev/`, so the tests do not change when the baseline dev run is made again.
  7. `make eval` calls `make run`, `make score` and `make table` one after the other (`$(MAKE)` in the recipe), not as prerequisites, so that `make -j` cannot change the order.
- D-new-judgecheck-01: The judge hand check (card RAG 5.9, `eval/judge-check.md`). Easy to reverse. Items 1, 3, 4 and 5 were decided by the agent, 2026-12-04; the owner can veto them in the diff. Item 2 is the owner's choice, 2026-12-04.
  1. Correctness labels for the 12 answerable dev answers, not 10. Two answers had an earlier label to check (d-multi-02, d-single-03).
  2. Faithfulness sample: 30 statements of the committed score (seed 20261204). A script reads them from `cache/faithfulness/` and stops before an API call.
  3. A blind first pass, then a review of each difference with the judge reason. `eval/judge-check.md` gives the two numbers and each changed label.
  4. Faithfulness hand labels use the Ragas definition: the passages only, not the question.
  5. No judge prompt change. The total agreement is 80% or more in the two passes [run, 2026-12-04, `eval/judge-check.md`]. One region error in 4 labels is not sufficient to change a prompt on dev.
- D-new-app-04: `POST /ask` returns exactly the `answer()` result, checked with `check_result` (ARCHITECTURE.md §2.2), so the HTTP contract is the §2.2 contract. The source cards get the page title and the region from a separate `GET /pages` (from `data/manifest.csv`). The app is made by a factory `create(answer)`: the tests give the fake pipeline, and the app has no object at module level.
- D-new-app-05: The page has no timeout of its own (RULES.md §7: no hidden timeout). The SDK timeout `api_timeout_seconds` (120 s, §5) stops a slow model call, and the page shows it as the error state with the SDK name, the error class and the cause (HTTP 502). An SDK error is not wrapped in the pipeline, so the app maps `openai.APIError` and `anthropic.APIError` to HTTP 502.
- D-new-app-06: The host and the port of `make app` are not parameters in `config/*.yaml`. The host `127.0.0.1` is a requirement (PLAN.md R-15), not a value to tune, so it is fixed in the `Makefile` and T-api-06 checks it. The port is the uvicorn default 8000, and uvicorn writes the host and the port in its startup line (`Uvicorn running on http://127.0.0.1:8000`).
- D-new-app-09: The stream of `POST /ask/stream` is JSON lines (`application/x-ndjson`), not server-sent events: the page sends a POST with a JSON body, and the browser `EventSource` can only send a GET; `fetch` reads the lines with `getReader()`. The first event is read before the response starts, so the errors before it keep their HTTP status (§2.37). The production list of card RAG 9.5 is `docs/production.md`, not the README (owner: the README is card RAG 11.1 of the second contributor; the README gets a link after that merge). Selected by the agent, 2026-12-06.
- D-new-app-10: The app builds each version one time at the start (card RAG 12.3, ARCHITECTURE.md §2.39). Easy to reverse. Decided by the agent, 2026-12-08. The owner can change it in the diff.
  1. The versions are a parameter: `app_versions: [baseline, fixed]` in `config/app.yaml`. These are the versions of the ask page. A later version (for example `fixed-v2`, card RAG 12.8) needs one line of config.
  2. A version that is not loaded gives HTTP 422. The app does not build it during a request, because a slow request with no message is a silent fallback (RULES.md §7).
  3. `POST /ask` does not change. It calls `answer()`, as the contract check and T-api-07. The page does not use it.
  4. The keyword index and the cache write of the embedder get a lock. The other option, one pipeline for each thread, uses more memory and builds the index again for each thread.
  Weak point: the app reads the index only at the start, so after `make index` the app must start again. Test that can show that the choice is wrong: L-app-05 (the sources of a new question in less than 0.5 s).
- D-new-fixes-01: The fixes are cumulative: fix1 = baseline + section chunks; fix2 = fix1 + region filter; fix3a = fix2 + hybrid search; fix3b = fix3a + rerank; fix4 = fix3b + grounded prompt. Card RAG 7.2 says "Version `fix2` (= fix1 + this)", and card RAG 7.6 gives the chain baseline → fix1 → fix2 → fix3a → fix3b → fix4. PLAN.md "each fix is measured alone (ablation)" means one row for each step of the chain. Each fix is one group of new config values (ARCHITECTURE.md §5.5). A value that is not applicable has the value `null` (or `false`), not a fabricated number. ARCHITECTURE.md sections of the fixes start at §2.30, so they keep away from the numbers of the evaluation sections (§2.18 to §2.24).
- D-new-fixes-02: The section chunker (card RAG 7.1, ARCHITECTURE.md §2.30) uses the corpus loader `load_corpus` (one reader of `corpus-v1`, D-new-chunker-01), which now also gives the page title, the heading and the level. `CorpusSection` takes these 3 values as optional fields at the end, so that the test fixtures that make a `CorpusSection` with 3 values (`tests/test_score.py`) do not change. A small section (fewer than `chunk_min_tokens` tokens) joins the next section, not the one before it, because a short section is usually an introduction to the text that follows. A long section is cut at paragraph borders, then at line borders (the bank holiday lists have one date on each line), then in token windows. Each section of a joined group is cut alone and the pieces are then packed, so each chunk has the header and the `section` of the section that its text starts with (the code review of 2026-12-04 found 5 of 437 chunks with the header of an earlier section). The code is one class `SectionChunker(encoding, size, minimum)`, so no function takes more than 3 values. The chunk `url` is the section URL (the guide part), so a citation of a fix1 source points to the part of a GOV.UK guide that holds the text.
- D-new-fixes-03: The region rules of fix2 (card RAG 7.2, ARCHITECTURE.md §2.31) are a list of place names in `RegionRules.PLACES`, not a config file: they are data of the rule, not a value to tune, and T-fix2-03 checks them. The list has the region names and the main towns of each region, and it was made from general knowledge and the 15 dev questions, never from the test set (R-08). "NI" is matched only in upper case and not before "number" or "contribution(s)", because "NI number" means National Insurance. "Bangor" and "Newcastle" are not in the list (Bangor is a town in Northern Ireland and in Wales; Newcastle is a town in County Down, Northern Ireland, and a city in England; the code review of 2026-12-04 found Newcastle). A question that names both regions has no region, so it gets no filter: a wrong filter removes the correct page, and no filter only keeps the baseline behaviour.
- D-new-fixes-04: The reranker of fix3b (card RAG 7.4, ARCHITECTURE.md §2.33) asks for a JSON ranking with the structured output of the API and accepts only a ranking that gives each passage number exactly one time. Any other reply stops the run with `RerankError` (RULES.md §7: no silent fallback, the same rule as D-new-fix4-01 for the answer). The rerank call uses the answer settings `answer_effort` and `answer_max_tokens` and the client of the answer model, so fix3b adds only the two rerank values and the comparison with fix3a stays fair. The variant with 6 chunks is its own version `fix3b-top6`, so its runs, cache and results do not mix with fix3b. `Pipeline` makes the reranker from the generator, so no constructor takes more than 3 values.
- D-new-fixes-05: The 8 fix keys of `PipelineConfig` (`chunker`, `chunk_min_tokens`, `region_filter`, `fusion_candidates`, `fusion_k`, `rerank_model`, `rerank_candidates`, `prompt`) default to "off" (`fixed`, `null`, `false`, `null`, `null`, `null`, `null`, `baseline`), and `config/baseline.yaml` and `config/fixed.yaml` keep the bytes of `main`. Reason: the runner compares the sha256 of the config file (ARCHITECTURE.md §2.12, D-new-metrics-09), so a changed baseline file would void the committed baseline dev run of `cbefa6f` (a new paid run, and the numbers move again; handover 27 v2: "compare with the committed baseline run"). Weak point: the settings rule "a missing key is an error" no longer holds for these 8 keys, so a fix config that forgets a key gets "off". T-fix1-12 checks that each `config/fix<n>*.yaml` writes out every key and that the baseline and fixed files have none of them. Selected by the agent on 2026-12-05 (the contributor does not decide technical questions); the owner can change it. ACCEPTED 2026-12-05, decided by the agent at the owner's request: T-fix1-12 checks the weak point. At the freeze of `config/fixed.yaml` (card RAG 7.6), that file gets each key of the selected fix version, because the committed baseline-code `fixed` runs are not used; T-fix1-12 then checks `config/fixed.yaml` as a fix config.
- D-new-fixedv1-04: `prompts/grounded-v2.txt` is a new file and `GroundedV2Generator` a subclass with only its own prompt path; `pipeline.GENERATORS` maps the 3 prompt names to their generator. Reason: `prompts/fixed.txt` keeps the prompt of the committed fix4 runs, and a table makes a fourth prompt one line. Selected by the agent, 2026-12-05.
- D-new-fixedv1-05: `eval/ablation.md` §4 rule 1: "worse" means worse by two answers or more, so that rule 1 and rule 4 agree; `fix2` stays (`eval/ablation.md` §5 item a). Decided by the agent at the owner's request, 2026-12-05.
- D-new-final-01: The one command of PLAN.md R-09 is the command of card RAG 8.2, `make compare A=baseline B=fixed SET=test`. On the test set it writes `results/comparison.md` and `.csv` (ARCHITECTURE.md §2.21), not `results/compare/baseline_vs_fixed_test.*`, so there is one copy of the published numbers and no copy step. Any other pair on test stops with a `TableError`, because only `baseline` and `fixed` run on test (R-08). Not selected: a new `make comparison` target (a second name for the same command) or a copy of the compare file (two files that can disagree). "Failures included" (R-09) is met by the failure rows of the table (correct / partial / wrong, refused / hedged / answered, false refusals, wrong-region answers); the list of each failed test question with its cause is a judgement of a person, so it goes into `docs/limits.md` §2 (card RAG 8.2), not into the command output. Selected by the agent on 2026-12-05; the owner can change it.
- D-new-fixedv2-08: The parts of card RAG 12.5 (D-new-fixedv2-07 items A to C), selected by the agent, 2026-12-07: (1) one new version key `answer_thinking` (`null`, `disabled` or `between_tools`; ARCHITECTURE.md §5, §2.38) with the default `null` (no `thinking` field in the request), so `config/baseline.yaml` and the frozen `config/fixed.yaml` keep their bytes and their requests; a value that is not `null` needs `answer_effort` `high` or lower (the provider rule); T-fix1-12 expects the key only in the configs from `fix9` on; (2) item B is the prompt `grounded-v4` (`prompts/grounded-v4.txt` = `grounded-v3` with the refusal rule and no `refused` rule) and `GroundedV4Generator`, so the earlier versions keep their reply format; (3) `fix9a` and `fix9b` keep `answer_effort` `medium` of `fixed`, so the change is only the thinking and the reply format; (4) item C: the runner calls `answer_stream()` (no retry) for each version, writes `first_text_ms` next to `result` in `outputs.jsonl` (an older line has no key), and the table gets the rows `first_text_p50` and `first_text_p95` ("not measured" for an older run; a run with the key in some lines only stops the table).
- D-new-fixedv2-04: `test-v2` in the question validator (card RAG 12.2, D-new-fixedv2-02): set name `test-v2`, file `questions/test-v2.jsonl`, id prefix `v-`; the plan counts and trap askers of `test`; the checks between each two sets (no question text in two sets; no topic in `dev` and `test` or in `dev` and `test-v2`). The runner refuses `test-v2` until card RAG 12.6 makes its guard (one run each of `baseline`, `fixed`, `fixed-v2`). Reason: the validator already holds the rules of the first test set, and a run before the guard exists could spend the set.
