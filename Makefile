.PHONY: install test lint ingest index ask eval

# The uv command. CI has no uv, so .claude/claude-files.json sets UV to a pinned `pipx run` (D-new-ci-01).
UV ?= uv
# Extra pytest arguments. check.sh sets them to select a test level.
PYTEST_ARGS ?=

# Install the locked dependencies. Fails if uv.lock does not match pyproject.toml.
install:
	$(UV) sync --locked

test:
	$(UV) run --locked pytest $(PYTEST_ARGS)

lint:
	$(UV) run --locked ruff check .
	$(UV) run --locked ruff format --check .

# The targets below are added in later milestones. Until then they stop with an error.
ingest:
	@echo "make ingest: not implemented yet (milestone 2: documents)" >&2; exit 1

index:
	@echo "make index: not implemented yet (milestone 4: baseline)" >&2; exit 1

ask:
	@echo "make ask: not implemented yet (milestone 4: baseline)" >&2; exit 1

eval:
	@echo "make eval: not implemented yet (milestone 5: evaluation)" >&2; exit 1
