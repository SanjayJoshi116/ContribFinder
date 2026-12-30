## 1. Backend

- [x] 1.1 Check the three request limits (D1); tests: defaults, the accepted forms, each wrong form for each limit, startup refused
- [x] 1.2 Refuse to start on missing migrations (D2 to D4); tests: none missing, one missing with its message, unknown migration in the database, database down (warning without details), connection closed, off outside production, `migrate` not blocked
- [x] 1.3 Add the coverage test (D5) and replace the rule in CLAUDE.md §7

## 2. Documentation

- [x] 2.1 Name the migration step in the README's deployment section

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move both ideas to "Shipped" in `ideas.md`
