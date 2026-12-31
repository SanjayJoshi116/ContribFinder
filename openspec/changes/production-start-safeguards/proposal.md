## Why

Before the first deployment, production has four traps. It starts with the example secret key, without GitHub credentials and with a frontend address on `localhost`. It waits without a limit for a database that does not answer (28 seconds in a test), so the health address cannot say 503 in the case it exists for. A probe that calls the server by its IP address gets 400, although the README says that probes work. And an encrypted Redis address passes the checks but fails in the task queue.

## What Changes

- **BREAKING** (production only): the start is refused with a secret key shorter than 50 characters, without GitHub credentials, or with a frontend or callback address that is not `https://` or points to the own machine.
- Connecting to the database gives up after 5 seconds. A limit in `DATABASE_URL` wins.
- The health address answers whatever host name the request carries. All other pages keep the host check.
- An encrypted Redis address (`rediss://`) works for cache, queue and health check, and must ask for the certificate to be checked.
- The unused result store of the task queue is removed.
- The README names the Redis setting that keeps a full Redis from dropping waiting jobs.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `api-platform`: values production refuses, database time limit, health probes by IP address, encrypted Redis.

## Impact

- Backend: `config/settings/base.py`, `e2e.py`, `core/checks.py`, one small middleware class, tests of the production start.
- Local use: only the time limit and the removed result store apply, neither is noticeable. No migration, no API change.
- No deployment exists, so nobody is locked out by the refused values.
