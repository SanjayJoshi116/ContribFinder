## 1. Optional steps

- [x] 1.1 `retry.py`: `decide_for_job`; `run_tracked_job` uses it, existing tests unchanged (D1)
- [x] 1.2 `sync.py`: optional steps skipped after a final GitHub failure, the rest without requests, `unfinished` recorded (D1 to D3)
- [x] 1.3 `dependencies_skipped` recorded (D6)
- [x] 1.4 Tests: rate limit beyond the maximum wait in each optional step; 503 on every attempt; no request after the failure; 401, a profile or repositories failure, an internal error and a cancellation unchanged; a retryable failure before the last attempt still retries; inline mode without a worker

## 2. Cooldown and summary

- [x] 2.1 `start_profile_sync`: no cooldown after an unfinished sync (D3); test both cases
- [x] 2.2 `coverage` function, serializer and view (D5); tests for complete, capped, truncated, unreadable, unfinished, old job and never synced; metadata not exposed
- [x] 2.3 `npm run api:sync`

## 3. Page

- [x] 3.1 Sentence builder and its line under "Last synced" (D7); tests for each part, for complete coverage and for null
- [x] 3.2 Update the seed data only if an existing browser test needs it

## 4. Checks and release

- [x] 4.1 Failing-request test over a whole sync (D8)
- [x] 4.2 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend `npm test`, `lint`, `format:check`, `typecheck`, `build`
- [x] 4.3 Release housekeeping (CLAUDE.md §8); update the `github` ideas in `ideas.md`
