## 1. Sync

- [x] 1.1 Keep and remove rules for links outside the plan (D1), maximum counts (D2)
- [x] 1.2 Re-check of kept links with progress (D3, D4)
- [x] 1.3 Correct the comment on `EVENTS_MAX_PAGES` in `client.py` (30 days, 300 events)
- [x] 1.4 Tests: every row of the D1 table; a second sync with overlapping pushes; pushes gone from the events; repository gone, private, transferred to the user, renamed, blocked; the re-check limit and order; retry in the middle; a link created by another user untouched

## 2. Words

- [x] 2.1 `collectors.py`: "push" and "pushes"; `evidence.ts` labels; tests
- [x] 2.2 `PrivacyPage.tsx`: contributions kept after GitHub stops listing them

## 3. Checks and release

- [x] 3.1 Compare: with a real account, note the skills before, sync, wait or remove the events from a recorded answer, sync again; the skills from pushes stay. Report to the owner before release
  - 2026-12-27: not compared with a real account, the owner's has no pushes to other repositories. Accepted by the owner on the tests: `test_lasting_contributions.py` (the link and its count stay) and `test_profiling_collectors.py` (a stored push is evidence)
- [x] 3.2 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend `npm test`, `lint`, `format:check`, `typecheck`
- [x] 3.3 Release housekeeping (CLAUDE.md §8); update the `github` ideas in `ideas.md`

## 4. Fewer requests

- [x] 4.1 Re-check stale repositories only (D6)
- [x] 4.2 Test: a repository read recently is not asked for
