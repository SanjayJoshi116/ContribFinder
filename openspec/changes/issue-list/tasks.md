## 1. Backend

- [x] 1.1 Count the relevant issues in `match_issues` and store `Recommendation.matching_issue_count` with a reversible migration; return it in the detail; tests
- [x] 1.2 Add `GET /api/v1/issues` with pagination, order and filters; tests for every scenario, the 401, and the number of queries
- [x] 1.3 Return the contributing guide's address and the setup facts with the issue detail; tests

## 2. Frontend

- [x] 2.1 Run `npm run api:sync`
- [x] 2.2 Add the page, its route and the navigation entry, with filters and page number in the address; tests for every scenario
- [x] 2.3 Lead back from the issue page to the list it was opened from; tests from the list, from a project and from a direct link
- [x] 2.4 Show the guide and the setup facts on the issue page with the component of the project page; tests
- [x] 2.5 Show "5 of 14 matching issues" on the project page; tests with more, equal and 0

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build. When `tests/test_sample.py` fails, run `export_sample`
- [x] 3.2 Add one browser test: filter the list, open an issue, go back; run `npm run e2e`
- [ ] 3.3 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`; retake the affected screenshots
