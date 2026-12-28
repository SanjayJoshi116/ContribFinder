## Why

The long steps of a sync and a discovery show only "In progress", for a minute or two each. A user cannot
tell whether anything moves or how much is left, although the job already stores both numbers.

## What Changes

- A running job carries `progress`: how many units of the current step are done, out of how many. Null for
  steps without units.
- Onboarding shows it next to the running step ("12 of 40"), the discovery card below its text.

Not included: an estimate of the time left, a bar or percentage, an overall count for the whole pipeline, and
counts for the keyword search, which stores none and would need new writes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sync-jobs`: a new requirement for the progress of a running step.
- `web-client`: a new requirement for how it is shown.

## Impact

- Backend: a small pure function over the job's metadata, `jobs/serializers.py`. No migration, no extra query.
- Frontend: `SyncSteps`, `DiscoveryCard`.
- API: one field added; the OpenAPI schema is regenerated.
- Apply after `job-waiting-state`: both change the job serializer and the discovery card.
