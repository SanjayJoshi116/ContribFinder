## Why

Deleting the account, disconnecting GitHub, signing out and signing out other devices are promises of the privacy and account pages. Two of them cannot be undone. Only tests of single parts check them; of these actions a browser test covers just "Delete GitHub data". Tried by hand in a browser on 2026-12-31: all four work, also with GitHub unreachable. A test keeps it that way.

## What Changes

- Browser tests for: log out, sign out other devices, disconnect GitHub, delete the account.
- The seed gives one user two sessions, so that "other devices" can be tested with a real second one.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-client`: browser tests of the ways to leave.

## Impact

- `apps/backend/e2e/management/commands/e2e_seed.py` and its test; `apps/frontend/e2e/fixtures.ts`, a new `e2e/leaving.spec.ts`.
- A few seconds more in the browser test job. App code, API, database, ranking: none.
