## 1. Reading

- [x] 1.1 `GITHUB_MANIFEST_MAX_FILES`, `GITHUB_MANIFEST_EXCLUDED_DIRS` (`env_list`): settings, checks, `.env.example`
- [x] 1.2 Client method for the recursive tree with the truncated flag (D1); recorded fixture
- [x] 1.3 Pure path selection (D2, D3) with table tests: depth order, the limit, excluded folders in any case and at any level, dot folders, long paths, oversized files, symlinks and submodules
- [x] 1.4 `read_manifests` accepts chosen paths; the sync uses the tree with the fallback (D5); candidate analysis unchanged

## 2. Tests

- [x] 2.1 Sync: monorepo, same package twice, truncated tree, tree over the size limit, empty repository (409), 404, 451, rate limit; a file removed between listing and reading
- [x] 2.2 Profile: Django found from `apps/backend/pyproject.toml`, evidence names the path; candidate analysis sends the same requests as before

## 3. Checks and release

- [x] 3.1 Compare: skills of one or more real accounts before and after (this repository's owner has a monorepo); list what was added and judge each addition. Report to the owner before release
  - 2026-12-27, the owner's account: four skills come only from files below the root. `numpy` and `openapi` are correct (owner). `jquery` and `bootstrap` are wrong: they come from the `package.json` of a copied plugin (`bootstrap-multiselect`) in a folder no exclusion names. Accepted by the owner as a known limit (design.md, Risks): seen in one old project
- [x] 3.2 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [x] 3.3 Release housekeeping (CLAUDE.md §8); update the `github` ideas in `ideas.md`

## 4. Fewer requests

- [x] 4.1 `manifests_read_at` with migration; the step leaves out unchanged repositories (D7)
- [x] 4.2 Tests: unchanged, pushed, older than the age, root-only read
