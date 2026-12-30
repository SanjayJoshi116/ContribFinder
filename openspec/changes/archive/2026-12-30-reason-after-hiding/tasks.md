## 1. Backend

- [x] 1.1 Add `feedback.set_dismiss_reason` and `PATCH /dismissed/{repository_id}` (D1); tests: entry and latest event, replaced reason, older dismissal's event unchanged, not hidden, hidden by another user, unknown and missing reason, 401, 403 without CSRF token, scores unchanged
- [x] 1.2 Run `npm run api:sync`

## 2. Frontend

- [x] 2.1 Ask in the undo notice and remove the menu and the reason parameters (D2, D3); tests: choice, failure, plain dismissal sends nothing more, undo after a choice, the timing tests that exist
- [x] 2.2 Show description, date, link and the reason select on hidden entries, and change the sentence (D4 to D6); tests: without description, adding and changing a reason, failure next to the control, distinct accessible names

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build
- [x] 3.2 Run `npm run e2e` (two browser tests use this notice; one names the removed button in a comment)
- [x] 3.3 Release housekeeping (CLAUDE.md §8); move both ideas to "Shipped" in `ideas.md`
