## 1. Seed

- [x] 1.1 Add the awkward projects and `e2e-awkward` (D1); test that no other seeded user has one of them
- [x] 1.2 Add the three states (D2) as read-only users; tests that each state is the one the API reports

## 2. Checks

- [x] 2.1 Add the users and pages to `e2e/pages.ts` and `fixtures.ts`, with one expected text per state (D3)
- [x] 2.2 Fix or record what the checks find (D4)

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest tests/test_e2e_seed.py`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build. Then `npm run e2e`
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move the ideas to "Shipped" in `ideas.md`
