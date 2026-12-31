## Why

All 25 seeded projects are Python, equally active, with short English names and texts, and every seeded user has a full list and finished jobs. So the browser tests never see a page where something wraps, is cut off, is missing or has failed. Those are the pages where users need the layout to hold.

## What Changes

- The seed adds a handful of awkward projects for one user of their own.
- It adds users in three difficult states: the first sync failed, a refresh waits for GitHub's limit, nothing was found.
- The checks of `check-every-page-in-browser` also run on these.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-client`: browser checks with difficult data and states.

## Impact

- `apps/backend/e2e/management/commands/e2e_seed.py` and its test; `apps/frontend/e2e/pages.ts` and `fixtures.ts`. Layout fixes for whatever it finds.
- API, database, ranking: none.
- After `check-every-page-in-browser`, whose checks it feeds.
