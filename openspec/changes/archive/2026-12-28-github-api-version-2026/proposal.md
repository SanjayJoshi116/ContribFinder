## Why

The client asks for GitHub API version `2022-11-28`, which GitHub supports until 2028-03-10. After
that, requests get a 410, which the issue listing reads as "issues disabled" and stores as "no
issues": it would fail quietly. The newer version `2026-03-10` changes nothing we depend on, so moving
now is cheap. Tests use recorded answers, so any other change on GitHub's side would also show up
first in production.

## What Changes

- The client and the token revocation ask for `2026-03-10`.
- A weekly CI run, also on demand, reads a few public repositories through the real client and fails
  when a value we rely on is missing, or when GitHub no longer lists our version as supported.
- It never runs on pull requests and is never required for a merge.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `github-data-sync`: the API version is named in every request, and stored answers of another
  version are not reused.
- `developer-tooling`: the weekly check.

## Impact

- Backend: `services/github/errors.py` (the constant), the cache key in `client.py`, test fixtures, a
  management command. CI: a new workflow. README and CLAUDE.md §6.
- No API, frontend, migration, setting or ranking change. Independent of the other changes.
