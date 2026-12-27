## Why

Only dependency files in a repository's root are read. A monorepo with `apps/backend/pyproject.toml`
therefore shows no Django; this repository is an example. Dependencies are the best evidence for
frameworks and libraries, so such users get a wrong profile and wrong matches.

## What Changes

- For the user's own repositories, a sync looks for the supported dependency files in the whole
  repository, with one request that replaces the root listing.
- Files closest to the root come first, up to 8 per repository. Vendored, generated, example, test
  and documentation folders are left out.
- Evidence names the full path, for example "apps/backend/pyproject.toml: django".
- When GitHub cannot list the whole repository, the root files are read, as today.

Not included: candidate projects. They keep root files only, so stored matches do not all move at
once.

This changes profiles, and so what is recommended. The benchmark starts from finished skills and
cannot judge it; the check is a before and after comparison on real accounts.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `github-data-sync`: which dependency files a sync reads.
- `skill-detection`: dependency evidence from files below the root.

## Impact

- Backend: `services/github/client.py` (tree request), `services/github/storage.py`,
  `services/github/sync.py`, two settings with a check and `.env.example`.
- No API, frontend or migration change: the stored path has room for 255 characters.
- Requests per sync: one listing per repository as before, plus the extra files (at most 7 more for
  each of 30 repositories). `github-request-resilience` first is better: a large tree needs its size
  limit.
