## Why

When a GitHub search times out, GitHub answers with status 200, part of the results and `incomplete_results: true`.
The client ignored that mark. A sync then deleted the contributions missing from the answer, with their skill
evidence, and a discovery run deleted the search records of missing projects (Bug_Backlog CR11-1).

## What Changes

- A sync keeps stored contributions when the search was incomplete, as when a limit cuts the list off.
- The dashboard says that GitHub returned only part of the contributions, and Refresh works at once.
- A discovery run keeps the old records of a query that was answered in part.

Not included: asking GitHub again within the same job (owner's decision), and a note on the keyword search page: it
deletes nothing and shows what was found.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `github-data-sync`, `sync-jobs`, `developer-profile`, `repository-discovery`

## Impact

- Backend: `services/github/client.py`, `services/github/sync.py`, `services/discovery/service.py`. No migration.
- API: one more field in `coverage` of `GET /api/v1/sync/status`.
- No scoring change.
