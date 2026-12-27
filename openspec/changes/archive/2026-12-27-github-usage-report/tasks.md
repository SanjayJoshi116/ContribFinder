## 1. Counting

- [x] 1.1 `services/github/usage.py` and the counters in the client (D1, D2)
- [x] 1.2 Sync, discovery (search and analysis threads) and keyword search create, pass and store it (D3)
- [x] 1.3 Tests: 200, 304, redirect, repeat, rate limit, missing or malformed headers; two attempts add up; threads; stored after a failure; nothing after a cancellation; no name, path or token in the stored value

## 2. Report

- [x] 2.1 Report module and `github_usage_report` command with `--since` and `--json` (D4)
- [x] 2.2 Tests: no jobs, jobs without the key, one job, percentiles, both options, nothing personal in the output
- [x] 2.3 README and CLAUDE.md §6

## 3. Checks and release

- [x] 3.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [x] 3.2 After one real sync and discovery, put the measured numbers in `ideas.md` and decide on "Wait for the hourly limit" and "Skip repositories that did not change"
  - 2026-12-27: numbers recorded, both ideas dropped (the second after a second sync: 22 of 24 requests answered 304)
- [x] 3.3 Release housekeeping (CLAUDE.md §8)
