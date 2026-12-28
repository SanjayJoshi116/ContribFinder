## 1. Backend

- [x] 1.1 `recover_stale_jobs` stores the time of its run in the cache; an error is logged, never raised (D1)
- [x] 1.2 `check_background_work` in `core/health.py`; `background_work` in `HealthView` and `HealthSerializer` (D2 to D4)
- [x] 1.3 Tests: every scenario of the delta; the exact answer in `test_api_platform.py` gains the field
- [x] 1.4 `npm run api:sync`; README: what the field means and that it never causes a 503

## 2. Checks and release

- [x] 2.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend typecheck (generated types only)
- [x] 2.2 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
