## 1. Backend

- [x] 1.1 `counts_for_profile` with migration; round-trip test passes
- [x] 1.2 `build_input` and the discovery topics leave such repositories out (D4); `owned_names` unchanged
- [x] 1.3 Rerun of a running analysis (D3): shared helper, recommendation tests unchanged
- [x] 1.4 Service and `PUT` endpoint (D2); `counts_for_profile` in the repository list
- [x] 1.5 Tests: skills, interests, languages, summary, experience and search topics without the repository; kept over a sync; foreign, contributed, fork and unknown ids; unchanged choice starts no job; no profile yet; running analysis; running sync; CSRF and sign-in; never a candidate; deletion

## 2. Page

- [x] 2.1 `npm run api:sync`; mutation in `features/sync/api.ts`
- [x] 2.2 Edit mode in `RepositoryList.tsx` (D5): labelled check boxes, focus moves to the first box and back to the button, marks in the list
- [x] 2.3 Privacy page: the choice is stored with the repository links
- [x] 2.4 Tests: draft, cancel, save, error keeps the draft, forks without a box, marks

## 3. Checks and release

- [x] 3.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend `npm test`, `lint`, `format:check`, `typecheck`, `build`
- [x] 3.2 Browser test with its own seeded user (`MUTATING_USERS`): leave one repository out and see the mark; run `npm run e2e`
- [x] 3.3 Release housekeeping (CLAUDE.md §8); update the `github` ideas in `ideas.md`

## 4. Review fixes

- [x] 4.1 Discovery runs again after a separate analysis (D6); a waiting choice survives a lost worker (D3)
- [x] 4.2 Analysis in the sync status, shown on the dashboard; a refused save reloads the list (D5); `npm run api:sync`
- [x] 4.3 Tests for both
