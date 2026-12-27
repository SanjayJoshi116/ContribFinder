## Why

GitHub lists a user's public events for the past 30 days only, at most 300. A contributor link that is
no longer observed is deleted, so somebody who pushes to a project without pull requests loses that
evidence, one of the strongest kinds, a month after the last push. Pull requests beyond the newest 200
and repositories beyond the top 20 disappear the same way.

## What Changes

- A contribution once seen stays, with the time it was last observed. It is removed only when GitHub
  shows that it no longer holds: the repository is gone or private, it now belongs to the user, or a
  complete pull request search no longer finds the pull requests.
- Counts never drop because GitHub stopped listing something: the larger of the stored and the new
  count is kept. They are never added up, so no push is counted twice.
- Each sync re-checks some of the kept repositories, so deleted and private ones go.
- Evidence reads "2 pushes" instead of "2 recent pushes"; the date is already shown next to it.
- The privacy page says that contributions are kept after GitHub stops listing them.

This changes profiles, and so what is recommended. The benchmark starts from finished skills and
cannot judge it; the check is a before and after comparison on real accounts.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `github-data-sync`: when contributor links are kept and removed.
- `skill-detection`: pushes count after GitHub stops listing them.

## Impact

- Backend: `services/github/sync.py`, the wrong "~90 days" comment in `client.py`,
  `services/profiling/collectors.py`. Frontend: `features/profile/evidence.ts`, `PrivacyPage.tsx`.
- No migration, setting or API change. Up to 40 more requests per sync.
- After `github-request-resilience`, whose rule for unreadable events this one extends.
