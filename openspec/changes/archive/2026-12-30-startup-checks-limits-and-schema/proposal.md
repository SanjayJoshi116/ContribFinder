## Why

Two mistakes pass the start and then break pages. A request limit with a typing error (`THROTTLE_ANON="60 per minute"`) makes `GET /auth/csrf/`, which signing in needs, answer 500, while health, which has no limits, says that all is well. And the production image does not migrate: on a database that is behind the code, pages that read new columns fail. Both are deployment mistakes, so this matters before the first deployment.

## What Changes

- Production refuses to start when a request limit is not a positive number per second, minute, hour or day.
- The production web server, worker and scheduler refuse to start while migrations are not applied. A database that is ahead of the code is allowed (rollback); one that cannot be reached only gives a warning.
- A test fails when a numeric or structured setting has no check, instead of a rule in CLAUDE.md.
- The README's deployment section names the migration step.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `api-platform`: what is validated at startup, and a new requirement on the database schema.

## Impact

- Backend: `core/checks.py`, `core/startup.py`, tests.
- Deployment: `manage.py migrate` has to run before a new version starts. Local start and Compose already do that and are not affected (startup checks are off there).
- API, frontend, stored data, ranking: none.
