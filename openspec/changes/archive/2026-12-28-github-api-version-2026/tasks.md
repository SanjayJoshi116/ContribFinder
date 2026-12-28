## 1. Version

- [x] 1.1 `API_VERSION` to `2026-03-10`; version in the ETag cache key (D1)
- [x] 1.2 Fixtures without `assignee`; keep one test with it; test that a cached answer of another version is not used

## 2. Weekly check

- [x] 2.1 `check_github_api` command (D2 to D4) with exit codes 0, 1 and 2; token only from the environment, never printed
- [x] 2.2 Tests with mocked answers: all fine, a missing field, an unsupported version, a newer version, GitHub down, rate limited
- [x] 2.3 `.github/workflows/github-api.yml` (D5); confirm that the command runs there without a database
- [x] 2.4 README, CLAUDE.md §4 and §6

## 3. Checks and release

- [x] 3.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; run the command once for real
- [x] 3.2 One real sign-in, sync, discovery and disconnect with the new version (needs the owner)
- [x] 3.3 Release housekeeping (CLAUDE.md §8); update the `github` ideas in `ideas.md`; after the merge, start the workflow once by hand
