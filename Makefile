.PHONY: install test lint ingest index ask eval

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

# The targets below are added in later milestones. Until then they stop with an error.
ingest:
	@echo "make ingest: not implemented yet (milestone 2: documents)" >&2; exit 1

index:
	@echo "make index: not implemented yet (milestone 4: baseline)" >&2; exit 1

ask:
	@echo "make ask: not implemented yet (milestone 4: baseline)" >&2; exit 1

eval:
	@echo "make eval: not implemented yet (milestone 5: evaluation)" >&2; exit 1
