## 1. Backend

- [x] 1.1 Add the scopes check `core.E062` (D1); tests: none, allowed, forbidden, mixed, separated by commas and by spaces, production start refused
- [x] 1.2 Add the table of stated periods and the warning `core.W006` (D2); tests: defaults silent, each of the four changed
- [x] 1.3 Extend `test_privacy_coverage.py`: each period stands in its entry on the page and equals the default

## 2. Documentation

- [x] 2.1 `.env.example` (allowed scopes; the check reminds of the page) and README

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move the ideas to "Shipped" in `ideas.md`
