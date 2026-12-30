## 1. Backend

- [x] 1.1 Add `SavedRepository.issue_ids` with a reversible migration; write it in `_store_saved` and `save_result` (D1); tests: outside the pool, below the first 50, no match, not loadable, saved from a search
- [x] 1.2 Return `match.issues` and `recommendation.relevant_issue_count` (D2, D3); tests: order, closed issue, every cause, several pages, number of queries
- [x] 1.3 Run `npm run api:sync`

## 2. Frontend

- [x] 2.1 Move the issue list of the search page into a shared component without changing that page (D4; its tests stay as they are)
- [x] 2.2 Show the linked number or the list on a saved entry (D3); tests for every scenario

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
