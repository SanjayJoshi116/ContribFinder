## 1. Backend

- [x] 1.1 Add `KeywordSearchResult.issue_ids` with a reversible migration and store the matched issues in `_step_ranking` (D5); tests
- [x] 1.2 Return `issues`, `saved` and `hidden_count` with the search; tests for closed issues, older results, hidden results, a released name (not counted as hidden) and the number of queries
- [x] 1.3 Add `feedback.save_result` and the unattributed form of `dismiss` (D2 to D4); tests: twice, hidden, replaced search, also recommended, racing a generation, event without rank and configuration, `feedback_report` shares unchanged
- [x] 1.4 Add the two `POST` endpoints (D1); tests for 401, 403 without CSRF token, 404 for a repository outside the user's results and for another user's results, an unknown reason
- [x] 1.5 Return no address and the former name for a saved or hidden project whose name was taken; return `restored` for a checked project that was hidden then and is not now; tests

## 2. Frontend

- [x] 2.1 Run `npm run api:sync`
- [x] 2.2 Split `SaveButton` and `DismissButton` into look and request without changing the recommendation pages (their tests stay as they are)
- [x] 2.3 Add both controls and the undo notice to the search results (D8); tests for success, failure next to the control, undo
- [x] 2.4 Show the issues of a result (D6); tests with, without and from before the change
- [x] 2.5 Say what was hidden (D7), and change the sentence that results are separate so that it stays true; tests
- [x] 2.6 Show both on their pages; tests

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build
- [x] 3.2 Add one browser test with its own seeded user: save a result, hide another, undo; run `npm run e2e`
- [x] 3.3 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
