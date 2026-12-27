## Why

The profile is built in the last step of a sync. When GitHub fails during languages, dependencies or
contributions, the job fails: a new user gets nothing, and a returning user keeps an old profile next
to new repositories. When a sync does finish with gaps (a cap, a blocked repository), the page says
nothing, so a skill that is missing for that reason looks like a judgment.

## What Changes

- Languages, dependencies and contributions become optional. When GitHub still fails one of them
  after the last attempt, the step is skipped, the remaining optional steps are skipped without
  asking GitHub again, and the profile is built from the data that is there.
- Such a sync ends as COMPLETED, and the cooldown does not apply, so the user can refresh at once.
- Unchanged: a rejected token, a failed profile or repositories step, a failed analysis and any
  internal error still fail the sync.
- The sync status gains a summary of what the last completed sync read. The dashboard shows it when
  something is missing, for example "Read 100 of 240 repositories. 2 could not be read."

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sync-jobs`: outcome of a sync with a failed optional step, cooldown, status summary, behaviour
  without a worker.
- `github-data-sync`: what happens to an optional step after the last attempt; unreadable manifests
  are recorded.
- `developer-profile`: the page says what the last sync could not read.

## Impact

- Backend: `services/github/sync.py`, `services/github/retry.py`, `services/jobs.py`,
  `jobs/serializers.py`, `jobs/api.py`. Frontend: `features/sync`, `routes/AppShell.tsx`, generated
  API types.
- API: a new nullable field in `GET /api/v1/sync/status`; nothing removed. No migration, no setting.
- Implement and archive after `github-request-resilience`: both change the requirement "Transient
  failure handling", and the text here contains the text of that change.
