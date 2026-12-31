## 1. Stand-in

- [x] 1.1 Add `scripts/e2e-github.mjs` (D1 to D5) with `scripts/e2e-github.test.mjs`: each refusal at sign-in, a code used twice, a new developer per sign-in, unknown addresses remembered
- [x] 1.2 Start it in `playwright.config.ts` on port 8002; point `config/settings/e2e.py` to it (D6); adapt `test_e2e_seed.py` and the comments that say GitHub is unreachable

## 2. Tests

- [x] 2.1 Add `e2e/first-visit.spec.ts` (D7)
- [x] 2.2 Check the revocations in `e2e/leaving.spec.ts`
- [x] 2.3 Break one step (the follow-up from sync to discovery; the one after a separate analysis is not used here) and see the test fail

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; `npm run test:scripts`, `lint:scripts`, `format:scripts`; frontend lint, format check, typecheck. Then `npm run e2e` twice
- [x] 3.2 README "End-to-end tests" and CLAUDE.md §6: the stand-in, and that a new GitHub request needs an answer there
- [x] 3.3 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
