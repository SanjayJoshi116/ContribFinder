## 1. Priority

- [x] 1.1 `priority=9` on `sync_repository`, `sync_repository_readme` and `sync_repository_issues`, with a one-line comment why (D1)
- [x] 1.2 Test: every task in `REFRESH_TASKS` has a lower priority (a higher number) than every task `services.jobs._task_for` returns

## 2. Checks and release

- [x] 2.1 By hand with the local Redis (db 1): worker stopped, queue refreshes, then start a sync; start the worker with one thread and see the sync run first (D3) (done 2026-12-28, after archiving: a sync, its discovery and generation ran before 6 refreshes queued earlier)
- [x] 2.2 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [x] 2.3 Release housekeeping (CLAUDE.md §8); a rule in CLAUDE.md §7 that a new upkeep task that fans out gets this priority; move the idea to "Shipped" in `ideas.md`
