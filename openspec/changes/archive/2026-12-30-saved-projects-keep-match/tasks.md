## 1. Store the match

- [x] 1.1 Add `match_label`, `match_reasons` and `matched_at` to `SavedRepository` with a reversible migration (D2)
- [x] 1.2 Let `load_repositories` take a missing search rank; tests
- [x] 1.3 Rank the saved projects that are not candidates in `RecommendationService.run` and write all saved entries in `_persist` (D3, D4); tests: outside the pool, below the first 50, no match, not loadable, saved meanwhile, unsaved meanwhile, cancelled job, recommendations unchanged by saves

## 2. Show it

- [x] 2.1 Return `not_recommended_reason` and `match` (label and reasons) in the saved list (D5); tests for every value, the order of the rules and the number of queries
- [x] 2.2 Run `npm run api:sync`
- [x] 2.3 Show label, first reason and the sentence on the saved page (D7), sharing the phrases for rules with the search page; tests for every scenario
- [x] 2.4 Name label and reasons in the privacy page's entry on saved projects; test

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build
- [x] 3.2 Measure a generation with 200 saved projects outside the pool on a test database (under 5 seconds) and note it in `design.md`
- [x] 3.3 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
