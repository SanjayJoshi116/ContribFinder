## 1. Backend

- [x] 1.1 `SyncJob.retry_at` and migration `jobs.0009` (D1)
- [x] 1.2 `Retry.code` and `Fail.retry_after` in `services/github/retry.py`; update the expectations in `test_github_sync.py` (D2)
- [x] 1.3 `run_tracked_job` stores `error_code` and `retry_at` on a retry and `retry_at` on a rate-limit failure; `claim_job` and `_end_jobs` clear both (D2, D3)
- [x] 1.4 `job_guard.is_waiting`; `retry_at` and `waiting` in `SyncJobSerializer` (D4)
- [x] 1.5 `ON_FAILED` replaces the `on_failed` parameter and the special case in `_fail_lost` (D6)
- [x] 1.6 Tests: every scenario of the `sync-jobs` delta; the retry path with `CELERY_TASK_ALWAYS_EAGER=False`; the existing `worker_lost` follow-up tests pass unchanged

## 2. Frontend

- [x] 2.1 `npm run api:sync`; the job builders in `test/render.tsx` get the new fields
- [x] 2.2 `waitingText` and the stored-time variant of `readyTime` in `features/sync/messages.ts`; the time in `failureMessage` (D5)
- [x] 2.3 Use them in `pipeline.ts` and `AppShell`, `OnboardingPage`, `features/discovery/messages.ts` and `features/search/messages.ts` (running and failed)
- [x] 2.4 Tests: every scenario of the `web-client` and `repository-discovery` deltas, with a fixed clock

## 3. Checks and release

- [x] 3.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format, typecheck, build
- [x] 3.2 By hand with Redis: start a sync with the worker stopped, see "waits to start" after a minute, start the worker, see the sync finish (done 2026-12-28, after archiving: status API read with the worker stopped; the page text is covered by its tests)
- [x] 3.3 Release housekeeping (CLAUDE.md §8); replace the `_fail_lost` rule in CLAUDE.md §7; move the ideas to "Shipped" in `ideas.md`
