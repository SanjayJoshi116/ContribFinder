## Why

A job can wait up to 15 minutes for GitHub, and while no worker runs it waits without end. In both cases
the dashboard says "Syncing GitHub data…", as if work were going on. A job that failed on a long rate
limit advises "try again in a few minutes", although GitHub told us the real time and we dropped it.

## What Changes

- Every job the API returns carries `retry_at`: when a waiting job runs again, or from when a job that
  failed on a rate limit is worth starting again. Null when there is nothing to say.
- A job that waits to try again also carries the reason (`error_code`), as a failed one does.
- Every job carries `waiting`: true when it has been due for over a minute and no worker took it.
- The dashboard, onboarding, the discovery card and the search page say why a job waits and until when,
  and that a job waits to start.
- Internal: one mapping from job type to its failure hook, read by the task runner and by the code that
  ends jobs whose worker died. Today the second repeats the first by hand. No change in behavior.

Not included: waiting for GitHub's hourly limit instead of failing (`ideas.md` "GitHub"), refusing a start
before `retry_at`, and a time for a sync that completed with unfinished steps.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sync-jobs`: two new requirements, for the time and reason of a wait and for jobs nobody picks up.
- `web-client`: a new requirement for how waiting jobs are shown.
- `repository-discovery`: the discovery card no longer says that projects are being found while the job
  only waits.

## Impact

- Backend: `SyncJob` (one nullable column, `jobs.0009`), `services/jobs.py`, `services/job_guard.py`,
  `services/github/retry.py`, `jobs/serializers.py`, `github/tasks.py`.
- Frontend: `features/sync` (`messages.ts`, `pipeline.ts`), `features/discovery/messages.ts`,
  `features/search/messages.ts`, `OnboardingPage`, `AppShell`.
- API: fields added only; the OpenAPI schema is regenerated.
- Apply before `step-progress-counts`, which changes the same serializer and texts.
