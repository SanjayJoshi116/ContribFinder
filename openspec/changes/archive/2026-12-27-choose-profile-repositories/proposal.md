## Why

Coursework, a tutorial or an old job's stack shapes the profile, and the only way out is to change
something on GitHub. The product promises that the user can steer their results, and this is the one
input they cannot touch.

## What Changes

- The repository list on the profile page gets "Choose repositories": check boxes, then Save.
  Repositories without a check mark no longer count for the profile.
- Saving starts one new analysis from stored data, followed by new discovery and recommendations.
- The choice survives later syncs. Repositories that are left out are marked in the list.
- They still count as the user's own, so they are never recommended to them.

Not included: contributed repositories, which the list does not show; choosing single skills; and
keeping the choice for a repository that leaves the synced set (it was deleted, became private or
dropped below the 100 most recently pushed).

This changes profiles only for users who use it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `developer-profile`: the user can leave own repositories out of the profile.

## Impact

- Backend: a flag on `UserRepository` (migration), one endpoint, `services/profiling/analysis.py`,
  `services/discovery/service.py`, `services/jobs.py`. Frontend: `RepositoryList.tsx`,
  `features/sync/api.ts`, privacy page, generated API types.
- API: one new field in the repository list and one new endpoint; nothing removed.
- Independent of the other changes; most useful after `nested-manifests`.
