## Context

`core/startup.py` runs the system checks in production (`RUN_STARTUP_CHECKS`) and refuses errors. Two existing messages are warnings: `core.W001` (no GitHub credentials) and Django's own for a short secret key. `CommonMiddleware` is where a request with an unknown host gets its 400. `REDIS_URL` feeds the cache, the queue, the queue's result store and the health check.

## Goals / Non-Goals

**Goals:** a deployment with a mistake fails at the start, not at the first sign-in.

**Non-Goals:** a time limit for queries; a second Redis address; old secret keys after a change; choosing a host.

## Decisions

**D1. The production-only errors are system checks that ask `RUN_STARTUP_CHECKS`.** `manage.py check` with production settings then shows them all at once. IDs `core.E063` (key), `core.E064` (credentials), `core.E065` (addresses). `core.W001` stays for development and gives way to the error in production.
Alternative: raise in `production.py`, as for `REDIS_URL`. That shows one mistake at a time and also blocks `collectstatic` during an image build.

**D2. 50 characters, Django's own threshold, instead of a list of known example values.** It covers `change-me` and the keys of the test settings. `npm run setup` generates a longer key.

**D3. The database limit is a default in `DATABASES["default"]["OPTIONS"]`,** set only when the address has none. `DATABASE_URL=...?connect_timeout=5` works today and needs no new setting. Tried on an address that never answers: 28 seconds without a limit, 5 with a limit of 3 (program start included).

**D4. A subclass of `CommonMiddleware` that skips its request step for the health path,** in `core/`, in the same place of the list. Tried with production settings: the health address answers 200 for a foreign host, all others 400. Nothing else in the chain asks for the host on that path; the exemption from the HTTPS redirect exists.
Alternatives: `*` in `ALLOWED_HOSTS` gives up the protection everywhere. A web server in front could set the host, but not every load balancer can.

**D5. `?ssl_cert_reqs=required` in the address, checked by `core.E066` in every settings module.** Tried without a server: with it, queue, cache and health check all want a valid certificate. Without it the result store refuses to start, and without the result store the queue would connect unchecked. `CERT_REQUIRED` breaks the cache, `none` and `optional` do not check, so only `required` passes. An own certificate authority can be added with `ssl_ca_certs` in the address.
Alternative: set the option in code for queue, cache and health check. Three places in three formats.

**D6. `CELERY_RESULT_BACKEND` goes, also in `e2e.py`.** Results are ignored already, and no code reads one. Celery then uses its disabled backend.

**D7. Redis advice in the README: `maxmemory-policy volatile-lru`.** Every GitHub and throttle entry in the cache expires; waiting jobs and the health records do not. So a full Redis drops only what expires anyway.

## Risks / Trade-offs

- [The production start tests use the test settings, whose key and addresses are now refused] → They set valid values in one fixture; the same fixture covers each refused value.
- [Someone wants to try production settings on their own machine] → Not possible without HTTPS anyway, because the session cookies need it.
- [A slow network needs more than 5 seconds to connect] → `connect_timeout` in the address.
- [The health address with a forged host] → It returns no address, no link and no personal data.

## Migration Plan

Nothing to migrate. Undo: revert.

## Open Questions

- A real encrypted Redis was not tried. It can be tested with a local certificate during the work, and otherwise at the first deployment.
