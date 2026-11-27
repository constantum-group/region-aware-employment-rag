# TESTS

Each test comes from a requirement (`PLAN.md`) or a module contract (`ARCHITECTURE.md`), not from the code. The test docstring gives the test ID and the requirement.

Levels:
- **unit:** no model, no API call. Runs in CI.
- **model:** real API calls, recorded data.
- **sim:** the full program with simulated inputs.
- **live:** manual checklist in this file. When a live test can be simulated, write a sim test.

Run: `./check.sh [unit|model|sim|all]` (until it exists: `make lint test`). Results go to `test-results/`.

ID format: `T-<module>-NN`, for example `T-settings-01`.

## Test entries

| ID | Requirement | Input | Expected result | Level |
|---|---|---|---|---|
| — | — | — | — | — |

No entries yet. The contributor approves each test list before Claude writes the entries.

## Live checklist

| ID | Requirement | Step | Expected result | Last result |
|---|---|---|---|---|
| — | — | — | — | — |
