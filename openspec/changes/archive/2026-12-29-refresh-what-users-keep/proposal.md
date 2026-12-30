## Why

Only projects in a candidate pool are refreshed. A saved project that leaves the pool keeps its last push date, so it slowly turns into "Low activity" even when it is active. A dismissed project, on the other hand, is never shown again but still takes a place in the pool and in every run's analyses.

## What Changes

- Projects that a signed-in user saved are refreshed like those in a pool.
- Dismissed projects no longer count for the pool cap and are not analyzed or refreshed for that user. Their pool entry stays, so "Restore" works at once.
- **Changes what users are recommended**, a little: a dismissed project makes room for another one. The scoring stays the same.

Not included: telling the user why a saved project is no longer recommended.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-analysis`: which projects the background task refreshes.
- `repository-discovery`: dismissed projects in the pool cap and the analysis.

## Impact

- Backend: `services/repositories/backlog.py`, `services/discovery/service.py`. No migration, no API change, no frontend change.
- GitHub: more refreshes for saved projects, fewer for dismissed ones; the batch size stays the limit.
- Found by reading the code: the local database has no saved or dismissed projects, so the effect is not measured.
