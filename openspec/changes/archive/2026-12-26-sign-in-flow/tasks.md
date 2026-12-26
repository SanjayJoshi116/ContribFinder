## 1. Pending sign-in, PKCE and return path (backend)

- [x] 1.1 Pending state as a record with issue time, verifier and path; the old shape counts as expired (D3)
- [x] 1.2 PKCE in `build_authorize_url` and `exchange_code`; `code_verifier` in the redacted log keys (D4)
- [x] 1.3 Path check, `next` on the start view and in OpenAPI, redirect on success and on failure (D1, D2)
- [x] 1.4 Tests: every scenario of the first two `github-authentication` requirements, a too long path, control characters, a deactivated user

## 2. Resume and other devices (backend)

- [x] 2.1 `services/jobs.py`: whether sign-in should start a sync (never synced, or access refused); the callback uses it (D5)
- [x] 2.2 `end_other_sessions` in `services/accounts.py`, the audit action with its migration, `POST /auth/logout-others` with the 409 (D6)
- [x] 2.3 Tests: the `sync-jobs` scenarios, two sessions, CSRF, 401, 409
- [x] 2.4 `npm run api:sync`; commit both files

## 3. Frontend

- [x] 3.1 One helper for the kept path: build, check and read it; use it in `endSession`, `RequireAuth` and `LandingPage`
- [x] 3.2 `SignInAgain` on the dashboard, discovery card, search page and onboarding (D7)
- [x] 3.3 "Sign out other devices" under `accountMutationKey`; mention it on the privacy page under sign-in sessions
- [x] 3.4 Tests: every `web-client` scenario; leaving on purpose keeps no path

## 4. Checks and release

- [x] 4.1 `auth.spec.ts`: the ended session keeps the page; run `npm run e2e` (browser flow changed)
- [x] 4.2 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format, typecheck, build
- [x] 4.3 One real sign-in with GitHub from a detail page: PKCE accepted, returned to the page
- [x] 4.4 Release housekeeping (CLAUDE.md §8); move the ideas to "Shipped" in `ideas.md`
