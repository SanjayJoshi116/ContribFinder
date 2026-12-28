## 1. GitHub client

- [x] 1.1 `PullRequestRef.number`, and a method that lists the file names of a pull request and says when the list is incomplete
- [x] 1.2 Client tests with recorded answers; both values in `services/github/api_check.py`, with its tests

## 2. Measurement

- [x] 2.1 The map from extensions and file names to catalog skills, with the test that keeps it complete (D3)
- [x] 2.2 The service: read per login, compare with the real rule, totals (D2, D4)
- [x] 2.3 The command `pull_request_language_report` with `--login` (repeatable), `--limit` and `--json`
- [x] 2.4 Tests: every scenario of the delta, a fork, an account without pull requests, a cut-off account

## 3. Checks

- [x] 3.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`

## 4. Measure and decide

- [x] 4.1 The owner chooses the accounts and runs the command, until the minimum of D5 is reached (at the owner's request, Claude chose 8 well-known public maintainers and ran it, 2026-12-28)
- [x] 4.2 Write the totals and the decision into `ideas.md`; when the idea is dropped, remove what D5 names
- [x] 4.3 Release housekeeping (CLAUDE.md §8, and the command in CLAUDE.md §6 when it stays)
