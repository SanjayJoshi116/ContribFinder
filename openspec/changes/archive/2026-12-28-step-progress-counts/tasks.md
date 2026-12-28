## 1. Backend

- [x] 1.1 `services/job_progress.py`: the table and `step_progress` (D1, D3)
- [x] 1.2 `progress` in `SyncJobSerializer`; adjust its docstring: metadata stays internal, apart from two counts (D2)
- [x] 1.3 Tests: every scenario of the `sync-jobs` delta; a sync and a discovery stopped in the middle of each step in the table, read through the status endpoints (D1)

## 2. Frontend

- [x] 2.1 `npm run api:sync`; the job builders in `test/render.tsx` get `progress`
- [x] 2.2 The count in `SyncSteps` and `DiscoveryCard` (D4, D5)
- [x] 2.3 Tests: every scenario of the `web-client` delta

## 3. Checks and release

- [x] 3.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format, typecheck, build
- [x] 3.2 Release housekeeping (CLAUDE.md §4 for the new file, §8); move the idea to "Shipped" in `ideas.md`
