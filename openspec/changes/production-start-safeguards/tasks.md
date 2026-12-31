## 1. Refused values

- [x] 1.1 Add `core.E063` to `core.E065` for production only (D1, D2); tests: each value, blank and default addresses, loopback in IPv4 and IPv6, all at once, development unaffected, no secret in the message
- [x] 1.2 Give the existing production start tests valid values in one fixture

## 2. Database and health

- [x] 2.1 Default `connect_timeout` (D3); tests: default, own value in the address
- [x] 2.2 Host check skipped for the health path only (D4); tests with production middleware: foreign host on health, on another API address, on the admin and on the path without the last slash
- [ ] 2.3 Try once: `DATABASE_URL` on an address that never answers gives 503 within a few seconds

## 3. Redis

- [x] 3.1 Remove the result store from `base.py` and `e2e.py` (D6); test that no task stores a result
- [x] 3.2 Add `core.E066` (D5); tests: missing, `none`, `CERT_REQUIRED`, `required`, unencrypted, empty, no address in the message
- [ ] 3.3 Try once with a local encrypted Redis: a trusted certificate works, an untrusted one is refused by cache, queue and health check

## 4. Documentation

- [x] 4.1 README "Deploying behind a proxy": refused values, probes by IP address, encrypted Redis, `volatile-lru` (D7); `.env.example`: `rediss://` and `connect_timeout`

## 5. Checks and release

- [x] 5.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [x] 5.2 Run `npm run e2e`, because the browser-test settings change
- [ ] 5.3 Start the local stack once: a sync runs through the worker (after the owner's issue sheet, K-9: the stack can generate recommendations)
- [x] 5.4 Release housekeeping (CLAUDE.md §8); move the ideas to "Shipped" in `ideas.md`
