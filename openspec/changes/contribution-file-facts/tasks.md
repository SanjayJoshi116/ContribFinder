## 1. Backend

- [x] 1.1 Client: keep the checked guide address in `CommunityProfile`; tests with recorded answers, including a foreign address
- [x] 1.2 Add `Repository.contributing_url` with a reversible migration
- [x] 1.3 Analysis: list `.github/ISSUE_TEMPLATE` when no template is reported; store both facts; tests for every scenario
- [x] 1.4 Return `contributing_url` in the recommendation detail; test
- [ ] 1.5 Add the guide address to `check_github_api` and run the command once

## 2. Frontend

- [x] 2.1 Run `npm run api:sync`
- [x] 2.2 Link the guide in the contribution guidelines with `ExternalLink`; tests with and without an address

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build. When `tests/test_sample.py` fails, run `export_sample`
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move "Find issue templates where projects keep them" and "Link the contributing guide" to "Shipped" in `ideas.md`
