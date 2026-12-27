## Why

Nobody knows what a sync or a discovery run costs in GitHub requests, or how close a user is to the
limit of 5,000 an hour: the rate-limit headers are read only after a refusal. The estimate from the
code is about 250 requests for a sync and 700 or more for a discovery run. Two ideas wait for this
number (waiting for the hourly reset, skipping unchanged repositories), and so does the budget for
many users (§5 in `ideas.md`).

## What Changes

- Every sync, discovery and keyword search records its request count, answers without changes (304),
  quick repeats, refusals by a rate limit, and the lowest remaining quota it saw.
- A new command `github_usage_report` prints totals and typical values per job type. Aggregates only,
  read-only, like `discovery_report`.

Not included: the background refresh, which has no job to record on, a dashboard, alerts, and any
change to how requests are sent.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `github-data-sync`: usage recorded per job, and a report over it.

## Impact

- Backend: `services/github/client.py`, a small `services/github/usage.py`, the three services that
  build clients, a management command, README and CLAUDE.md §6.
- No API, frontend, migration, setting or ranking change.
- Independent. Before any performance work; ideally after `github-request-resilience`, which adds
  the quick repeats counted here.
