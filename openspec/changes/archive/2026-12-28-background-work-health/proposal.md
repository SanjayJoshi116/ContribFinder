## Why

The health endpoint checks the database and Redis, so it answers "ok" while the worker or the scheduler is down
and no job runs. Whoever operates the app learns it only from users whose sync does not start.

## What Changes

- The health answer gets a field `background_work`: `ok`, `late`, `unknown` or `not_configured`.
- It is information only: it never turns the answer into "degraded" or HTTP 503.

It is worth applying once the app is hosted and something reads the health endpoint. Until then
`job-waiting-state` already tells the user that a job waits to start.

Not included: alerts, the number of workers, the length of the queue.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `api-platform`: a new requirement for background work in the health answer.

## Impact

- Backend: `jobs/tasks.py`, `core/health.py`, `core/api.py`, `core/serializers.py`.
- API: one field added to the health answer; the OpenAPI schema is regenerated.
- No database, frontend or dependency change. Independent of the other changes.
