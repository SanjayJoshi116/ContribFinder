## 1. Backend

- [x] 1.1 Add the parser for closing keywords; tests for every scenario, mixed case, a colon and the number limit
- [x] 1.2 `recent_pull_requests` returns the mentioned issues of open pull requests; test with a recorded answer
- [x] 1.3 Add `Repository.issue_pull_requests` with a reversible migration; store it with the activity part
- [x] 1.4 Return `open_pull_request_updated_at` for relevant issues and in the issue detail; tests, also that the number of queries is unchanged

## 2. Frontend

- [x] 2.1 Run `npm run api:sync`
- [x] 2.2 Show the note in `RelevantIssues` and on the issue page, with one shared text; tests with and without a time

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build. When `tests/test_sample.py` fails, run `export_sample`
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move "Say which issues somebody is already working on" to "Shipped" in `ideas.md`
- [x] 3.3 Keep the second step (another issue instead) in `ideas.md` as its own idea
