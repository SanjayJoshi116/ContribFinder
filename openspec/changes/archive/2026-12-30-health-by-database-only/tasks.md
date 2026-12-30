## 1. Backend

- [x] 1.1 Let only the database decide the status code (D1); change the tests on 503 without Redis; tests: database down, both down, Redis down
- [x] 1.2 Record every periodic task through the signal and start the clock of the others (D2, D3); tests: success, failure, a task that is not periodic, cache down, existing record not replaced, emptied cache
- [x] 1.3 Compare each task with its own interval and log late ones (D4, D5); tests: every scenario, one cache read, every entry of the schedule has a numeric interval
- [x] 1.4 Update the help text and run `npm run api:sync`

## 2. Documentation

- [x] 2.1 Update the README's paragraph on health: which code to route by, which value to watch

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend typecheck and format check (generated types)
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move both ideas to "Shipped" in `ideas.md`
