## 1. Preconditions

- [ ] 1.1 Confirm that the owner's issue sheet is graded (K-9) and that `issue-list` is archived; otherwise stop

## 2. Backend

- [ ] 2.1 Add `DismissedIssue` and the two actions with reversible migrations; delete the rows with the GitHub data; name the level in `services/locks.py`; classify the model in `test_privacy_coverage.py` (D1, D5)
- [ ] 2.2 Load hidden issues in `load_developer` and apply them in `match_issues` (D2, D3); tests: values with and without hidden issues are equal, evidence, all hidden, `total`, filters of the list, keyword search, baselines unchanged
- [ ] 2.3 Add the service functions and the two endpoints (D4); tests: 401, 403 without CSRF token, 404, twice, two users, racing a generation, issue stored again, closed issue, report shares unchanged
- [ ] 2.4 Return `hidden_issues` in the recommendation detail (D6); tests: closed issue left out, number of queries
- [ ] 2.5 Run `npm run api:sync`

## 3. Frontend

- [ ] 3.1 Add "Hide this issue" to the issue page and open the project's relevant issues afterwards (D6); tests: success, failure, lists fetched again
- [ ] 3.2 List hidden issues with "Show again" on the project page, and change the text for a project whose matching issues are all hidden; tests
- [ ] 3.3 Name hidden issues on the privacy page; test

## 4. Checks and release

- [ ] 4.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build
- [ ] 4.2 Add one browser test with its own seeded user: hide an issue, show it again; run `npm run e2e`
- [ ] 4.3 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
