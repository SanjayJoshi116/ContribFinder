## 1. Backend

- [x] 1.1 The client reads `incomplete_results` for both searches; every caller adapted (D1)
- [x] 1.2 Sync: links kept, `contributions_incomplete` in the coverage, no cooldown (D3)
- [x] 1.3 Discovery: records of a partly answered query kept (D4)
- [x] 1.4 Tests for each scenario of the deltas

## 2. Frontend

- [x] 2.1 `npm run api:sync`; the sentence in `coverageText`, with a test

## 3. Checks and release

- [x] 3.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format, typecheck, build
- [x] 3.2 Release notes of 0.12.84 and `Bug_Backlog.md` batch 84
