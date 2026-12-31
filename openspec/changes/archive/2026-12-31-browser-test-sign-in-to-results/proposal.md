## Why

Every user takes one way: "Continue with GitHub", sync, first list of projects. No test takes it. The browser tests start with a finished session and finished jobs, and the backend tests check each step alone against invented answers. A mistake between two steps would first be seen by a user.

## What Changes

- A small stand-in for GitHub answers on a local port during the browser tests: sign-in, profile, repositories, search, project data.
- One browser test signs in as a new developer and ends at a recommended project with an issue.
- With it, the tests of disconnecting and deleting the account also check that GitHub is asked to revoke the access.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-client`: a browser test from sign-in to the first recommendations.

## Impact

- New `scripts/e2e-github.mjs` with a test; `playwright.config.ts` starts it; `config/settings/e2e.py` points to it; a new `e2e/first-visit.spec.ts`; `e2e/leaving.spec.ts`.
- App code, API, database, ranking: none. Production cannot use the stand-in: both addresses of GitHub are fixed in `base.py` and changed only in the settings of the browser tests.
- After `browser-tests-for-leaving`, whose tests it extends.
