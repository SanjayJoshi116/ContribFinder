## 1. Backend

- [x] 1.1 Add `query.project`; tests: name, address with and without a path, other hosts, dots, words mixed in
- [x] 1.2 Add `KeywordSearch.outcome` and widen `keyword` to 140 characters, with a reversible migration
- [x] 1.3 Search step: look up, filter, store; ranking step: outcome; tests for every scenario, a retry and a project under analysis elsewhere
- [x] 1.4 Test that neither a failed lookup nor a failed job logs the name
- [x] 1.5 Accept the input in the start endpoint and return `outcome`; tests

- [x] 1.6 After the security review: refuse private repositories in the GitHub client; log a failed analysis by id; tests

## 2. Frontend

- [x] 2.1 Run `npm run api:sync`
- [x] 2.2 Raise the field's length limit; field label, hint and error text; the outcome in words from a complete map; tests for a match, each group of reasons and rejected input
- [x] 2.3 Mention a checked project in the keyword entry of the privacy page

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build. When `tests/test_sample.py` fails, run `export_sample`
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move "Would this project suit me?" to "Shipped" in `ideas.md`
