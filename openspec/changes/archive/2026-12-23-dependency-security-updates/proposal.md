## Why

The weekly `Dependency audit` workflow has failed since 2026-12-07: advisories published after
0.12.80 cover locked versions of Django (15 CVEs, 5.2.17), `cross-spawn` (7.0.6), `react-router`
(8.4.0) and `vite` (8.3.5). Every fix is inside the declared version ranges.
A local audit on 2026-12-23 added `sqlparse` (0.6.0), `es-toolkit` (1.52.0) and `parse5` (8.0.1).

## What Changes

- Backend lock: Django 5.2.17 → 5.2.20, `sqlparse` 0.6.0 → 0.6.1.
- Root lock: `cross-spawn` 7.0.6 → 7.1.2 (dev only, through ESLint).
- Frontend lock: `react-router` to 8.5.1 or later, `vite` to 8.3.7 or later, `cross-spawn` to
  7.1.1 or later, `es-toolkit` to 1.53.1 or later, `parse5` to 8.1.1 or later. The owner runs this install (`--allow-remote=all`).
- `audit-accepted.json`: the `picomatch` entry (GHSA-fc5q-39xc-vjpf) is removed; the audit
  reports it as unused.

## Capabilities

None added or modified: `developer-tooling` already requires the audit and its accepted list.

## Impact

Lockfiles and `audit-accepted.json` only. No application code, API, schema, ranking or migration
change. Patch release 0.12.81.
