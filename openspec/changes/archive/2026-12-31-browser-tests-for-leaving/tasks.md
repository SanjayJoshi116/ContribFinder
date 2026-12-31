## 1. Seed

- [x] 1.1 Add `e2e-logout`, `e2e-devices`, `e2e-disconnect` and `e2e-delete-account` to `MUTATING_USERS`, and the second session `e2e-devices-other` (D2); extend `test_e2e_seed.py`
- [x] 1.2 Add the names to `SeededUser` in `e2e/fixtures.ts`

## 2. Tests

- [x] 2.1 Add `e2e/leaving.spec.ts` with one test per action and the old session tried again (D1, D3)
- [x] 2.2 Break each promise once (keep the session in the view; for disconnecting also in the service, which ends it a second way) and see the test fail

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest tests/test_e2e_seed.py`, `ruff check`, `ruff format --check`, `mypy`; frontend lint, format check, typecheck. Then `npm run e2e`
- [x] 3.2 README "End-to-end tests"; release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
