## 1. Backend

- [x] 1.1 Add `DismissedRepository.saved_at` and change the default of `SavedRepository.saved_at` with a reversible migration (D1)
- [x] 1.2 Keep the save time in `dismiss` and restore the save in `restore`; tests: saved and not saved, first save time and place in the list, hidden before the migration, hidden from the search page, restored twice, racing a generation
- [x] 1.3 Record the copied `saved` event (D2); tests: `feedback_report` gives the same shares after save, hide, restore as after the save alone; a later unsave takes it back; a save without a recommendation stays unattributed
- [x] 1.4 Do not mark restored projects as new (D3); tests: Undo, Restore after a later sync, a project never hidden is still marked, fixed number of queries, scores and order unchanged

## 2. Frontend

- [x] 2.1 Fetch the saved list again after a restore (D5); test
- [x] 2.2 Move the confirmation to `components/` and ask before removing a saved project that is not recommended (D4); tests: cancel, confirm, failure next to the control, no question for a recommended project

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build
- [x] 3.2 Run `npm run e2e` (the Undo test covers this flow)
- [x] 3.3 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
