## 1. Backend

- [x] 1.1 Add the feature words as the last step of `classify.contribution_type` and bump `ISSUE_TAXONOMY_VERSION`; tests for every scenario, "feat(cli):" and "[FR]"
- [x] 1.2 Add `opened_by_project` to `IssueData` and `Issue` with a reversible migration; test with recorded answers
- [x] 1.3 Return it for relevant issues and in the issue detail; tests
- [ ] 1.4 Let `check_github_api` check `author_association` of issues; run it once the owner agrees to a live request

## 2. Frontend

- [x] 2.1 Run `npm run api:sync`
- [x] 2.2 Show the note in `RelevantIssues` and on the issue page; tests with and without it

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build. When `tests/test_sample.py` fails, run `export_sample`
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
