## Why

Two discovery changes are in the code and wait for the owner's blind judging (K-8): stored projects as candidates, and lower star ceilings. No command writes their sheets. They would have to be put together by hand from the database and from GitHub searches, which nobody has done.

## What Changes

- A command `project_sheet` writes a blind sheet of projects from two groups and a key, and evaluates it when graded. It knows two comparisons: stored projects against the current pool, and searches with the lower ceiling against the same searches with the full one.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendation-evaluation`: blind sheet for two groups of projects.

## Impact

- Backend: one module in `services/evaluation/`, one command; `DiscoveryService._stored_matches` becomes a function that needs no job; `plan_queries` can plan without lowered ceilings. README and CLAUDE.md §6.
- GitHub requests: none for stored projects, about 16 searches for the ceilings, with the user's own token.
- API, database, frontend, ranking: none. Builds on `blind-sheets-that-decide`.
