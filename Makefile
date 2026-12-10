.PHONY: install test lint ingest costs validate-questions spot-check check-frozen chunk context run score index ask app eval table compare showcase

# Shortcuts for people who use make. The check for every machine is
# `uv run --locked python tools/check.py <level>` (D-new-ci-08); make is not needed.

# Install the locked dependencies. Fails if uv.lock does not match pyproject.toml.
install:
	uv sync --locked

test:
	uv run --locked pytest

lint:
	uv run --locked ruff check .
	uv run --locked ruff format --check .

# Fetch the pages of data/topics.csv (pages that are saved are skipped), parse them,
# then write data/manifest.csv and the corpus statistics (ARCHITECTURE.md §2.3, §2.4, §2.6).
# It writes over the corpus-v1 files: use it only to make a new corpus version.
ingest:
	uv run --locked python -m ragdemo.ingest.fetch
	uv run --locked python -m ragdemo.ingest.parse
	uv run --locked python -m ragdemo.ingest.manifest

# Print the number of logged API calls and their total cost (ARCHITECTURE.md §2.7).
costs:
	uv run --locked python -m ragdemo.costs

# Check the question sets against corpus-v1 and the plan (ARCHITECTURE.md §2.8).
# SETS: the sets to check. The default checks the two sets together, so the check
# between the sets (D-new-questions-01) runs each time (card RAG 3.3).
# COMPLETE=1: the exact plan counts (card RAG 3.8 runs COMPLETE=1 SETS="dev test").
SETS ?= dev test
validate-questions:
	uv run --locked python -m ragdemo.eval.questions $(if $(COMPLETE),--complete) $(SETS)

# Print the fixed random sample of the test set for the spot-check (ARCHITECTURE.md §2.9).
spot-check:
	uv run --locked python -m ragdemo.eval.spot_check

# Check that questions/test.jsonl agrees with eval/frozen.sha256 (ARCHITECTURE.md §2.10).
check-frozen:
	uv run --locked python -m ragdemo.eval.frozen

# Write the chunks of corpus-v1 for one pipeline version to data/index/<VERSION>/chunks.jsonl
# (ARCHITECTURE.md §2.11). VERSION is the name of a config/<VERSION>.yaml file.
VERSION ?= baseline
chunk:
	uv run --locked python -m ragdemo.index.chunk $(VERSION)

# Run each question of SET through answer() of VERSION and save the raw results to
# results/<VERSION>/<SET>/ (ARCHITECTURE.md §2.12). SET is dev, test or test-v2 and has no
# default. A run on test checks the freeze and runs one time for each version.
# FORCE=1 (only the value 1) starts again and keeps the old results in superseded/
run:
	uv run --locked python -m ragdemo.eval.runner $(VERSION) $(SET) $(if $(filter 1,$(FORCE)),--force)

# Score the saved answers of a complete run and write results/<VERSION>/<SET>/scores.jsonl
# (ARCHITECTURE.md §2.18). No answer() call. SET is dev, test or test-v2 and has no default.
score:
	uv run --locked python -m ragdemo.eval.score $(VERSION) $(SET)

# Embed the chunks of data/index/<VERSION>/chunks.jsonl and write the index next to them
# (ARCHITECTURE.md §2.13). Real API calls; a vector in cache/embeddings/ costs no call.
index:
	uv run --locked python -m ragdemo.index.embed $(VERSION)

# Write the missing search line of each chunk of data/index/<VERSION>/chunks.jsonl to
# data/context/<context_model>.jsonl (fix10, ARCHITECTURE.md §2.40). Real API calls; a chunk
# that has a line costs no call. Run it after make chunk and before make index.
context:
	uv run --locked python -m ragdemo.index.context $(VERSION)

# Answer one question end to end (ARCHITECTURE.md §2.16). Real API calls.
# Example: make ask QUESTION="How long is my rest break?" REGION=NI VERSION=baseline
ask:
	uv run --locked ragdemo ask "$(QUESTION)" $(if $(REGION),--region $(REGION)) --version $(VERSION)

# Start the local API and the ask page; uvicorn prints the URL http://127.0.0.1:8000
# (ARCHITECTURE.md §2.25). Only on 127.0.0.1 (PLAN.md R-15). Each question makes real API calls.
app:
	uv run --locked uvicorn ragdemo.app:create --factory --host 127.0.0.1

# Run, score and tabulate one version on one set in one command (card RAG 5.8,
# ARCHITECTURE.md §2.12, §2.18, §2.21). SET is dev, test or test-v2 and has no default. Writes
# results/<VERSION>/<SET>/table.md and table.csv. Saved answers and judge replies are
# not paid for again. A run on test runs one time for each version (FORCE=1: see run).
eval:
	$(MAKE) run
	$(MAKE) score
	$(MAKE) table

# Write results/<VERSION>/<SET>/table.md and table.csv from a scored run (no API call).
table:
	uv run --locked python -m ragdemo.eval.table $(VERSION) $(SET)

# Compare two scored runs on the same set: results/compare/<A>_vs_<B>_<SET>.md and .csv
# (ARCHITECTURE.md §2.21). Example: make compare A=baseline B=fixed SET=dev
# On test the only pair is A=baseline B=fixed; it writes results/comparison.md and .csv (R-09).
compare:
	uv run --locked python -m ragdemo.eval.table --compare $(A) $(B) $(SET)

# Write the public showcase (PLAN.md R-19, ARCHITECTURE.md §2.41) to the folder OUT, with
# the video link VIDEO (optional). No API call. Example:
# make showcase OUT=logs/showcase-preview
showcase:
	uv run --locked python -m ragdemo.showcase $(OUT) $(VIDEO)
