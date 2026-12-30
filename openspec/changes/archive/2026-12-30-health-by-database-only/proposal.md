## Why

Without Redis the app still answers from PostgreSQL, by design, but health then says 503. A load balancer that follows it would remove every web server at once and turn a missing cache into a full outage. Health also watches only one of six periodic tasks: the others, among them the deletion of old audit addresses that the privacy page promises, could fail for weeks with nothing but log lines.

## What Changes

- The status code of the health answer depends on the database only. Without Redis the answer is HTTP 200 with `status: degraded` and `redis: unavailable`. **BREAKING** for a monitor that reads only the status code to notice a Redis outage.
- `background_work` is `late` when any periodic task has missed three of its runs, not only the job recovery. The log names the task; the public answer does not.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `api-platform`: the health check and its `background_work` value.

## Impact

- Backend: `core/api.py`, `core/health.py`, `config/celery.py`, `jobs/tasks.py`.
- API: same fields and values; only when 503 is sent changes. The description in the OpenAPI schema changes, so `api:sync` is needed.
- README: the paragraph on health for deployments. No migration, no frontend change.
