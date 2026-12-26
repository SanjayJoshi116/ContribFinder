## Why

When GitHub access is revoked or expires, the dashboard tells the user to sign in again but offers
no way to do it short of logging out. The session-ended notice promises "pick up where you left
off", but sign-in always lands on the dashboard.

## What Changes

- **Sign in again where the problem shows:** the dashboard, the discovery card and the search page
  show the sign-in button next to a failure that signing in fixes.
- **The failed work resumes:** signing in again starts a sync when the last sync or discovery failed
  because access was refused. Without this the old error would still be on the page.
- **Return to the page you were on** after signing in, for an ended session, a signed-out visit to a
  link, and the new button. Only the app's own signed-in pages are accepted.
- **PKCE** (S256) on every sign-in, as GitHub strongly recommends.
- **Sign out other devices** without deleting anything.

Not included: an account page and a list of devices (interface revamp, `ideas.md` §18), an account
picker, longer sessions.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `github-authentication`: new requirements for PKCE, the return path and signing out other devices.
- `sync-jobs`: a new requirement to resume after signing in again.
- `web-client`: new requirements for the sign-in button, the return path and the new control.

## Impact

- Backend: `accounts/views.py` and `urls.py`, `services/accounts.py`, `services/github/oauth.py`,
  `services/jobs.py`, `core/logging.py`, a new audit action (one migration).
- API: `GET /auth/github` takes an optional `next`; new `POST /api/v1/auth/logout-others`. Additions
  only.
- Frontend: `LandingPage`, `RequireAuth`, `app/session.ts`, `AppShell`, `DiscoveryCard`, the search
  page, the "Your data" area, `PrivacyPage.tsx`.
- Browser tests: `auth.spec.ts` changes, because the sign-in address gains a parameter.
- Independent of the other two changes. More useful once tokens expire (`expiring-github-tokens`).
