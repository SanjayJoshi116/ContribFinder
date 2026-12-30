## 1. Backend

- [x] 1.1 Add the error number in both places (D1, D2); tests: API view, outside a view, two errors, 4xx without number, number and traceback in one log entry, rollback as before
- [x] 1.2 Change the log filter (D4); tests: both lists, quoted and dictionary forms, address without user, address without password, the existing cases unchanged

## 2. Frontend

- [x] 2.1 Show the number in `Loaded` and `DetailLoaded` (D3); tests: 500 with and without number, 503 without envelope, offline, retry succeeds, failed refetch over shown data shows nothing

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move both ideas to "Shipped" in `ideas.md`
