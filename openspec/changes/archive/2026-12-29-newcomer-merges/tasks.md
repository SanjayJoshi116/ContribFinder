## 1. Backend

- [x] 1.1 `recent_pull_requests` counts occasional contributors; tests for every scenario of `repository-activity`
- [x] 1.2 Add the nullable snapshot field with a reversible migration and store it
- [x] 1.3 Return the count and `prs_sample_capped` with the activity signals; test, also for an old snapshot

## 2. Frontend

- [x] 2.1 Run `npm run api:sync`
- [x] 2.2 Add the fact to the activity section; tests for "At least", "None seen", "None" and "Not available"

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build. When `tests/test_sample.py` fails, run `export_sample`
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move "Show whether newcomers get in" to "Shipped" in `ideas.md`
