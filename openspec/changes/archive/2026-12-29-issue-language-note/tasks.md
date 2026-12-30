## 1. Backend

- [x] 1.1 Add the pure function (titles to code or none); tests for every scenario
- [x] 1.2 Add `Repository.issue_language` with a reversible migration and store it with the issues
- [x] 1.3 Return `issue_language` in the recommendation list and detail; test

## 2. Frontend

- [x] 2.1 Run `npm run api:sync`
- [x] 2.2 Show the note on the card and the detail page; tests with a language, a script and none

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build. When `tests/test_sample.py` fails, run `export_sample`
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move "Say when most issues are not in English" to "Shipped" in `ideas.md`
