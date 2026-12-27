## 1. Backend

- [x] 1.1 Remove the five fields from `GitHubUser`, the sync, the model, the serializer, factories and seeds; migration; round-trip test passes
- [x] 1.2 OpenAPI version 2.0.0 (D2); CLAUDE.md §8 names the new version
- [x] 1.3 Tests: the response holds exactly the kept fields; a sync with the five values in GitHub's answer stores none

## 2. Frontend

- [x] 2.1 `npm run api:sync`; test data; `PrivacyPage.tsx` ("Name and bio, to describe your profile")

## 3. Checks and release

- [x] 3.1 Check the order of the update steps in the README (old processes stopped before `migrate`)
- [x] 3.2 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend `npm test`, `lint`, `format:check`, `typecheck`, `build`
- [x] 3.3 Release housekeeping (CLAUDE.md §8), with the removal under "Removed" in the changelog; update the `github` ideas in `ideas.md`
