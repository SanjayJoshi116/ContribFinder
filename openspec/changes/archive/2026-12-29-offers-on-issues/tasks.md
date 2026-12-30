## 1. Measure

- [x] 1.1 Read one page of comments for the projects with recommended issues (about 27 public requests, once the owner agrees) and count how many of the six known offers it finds and how far back it reaches; record it in `design.md`. Below four: stop and ask the owner

## 2. Backend

- [x] 2.1 Add the parser for offers; tests for every scenario, capital letters, quotes and code
- [x] 2.2 Add the client method that returns issue numbers and times, with `store=False`; tests with a recorded answer, members, bots and an invalid answer
- [x] 2.3 Add `Repository.issue_offers` with a reversible migration; read and merge the offers with the issue part; tests for the left-out request, kept, newer and removed offers, and a failed request
- [x] 2.4 Return `offered_at` for relevant issues and in the issue detail; tests, also that the number of queries is unchanged
- [x] 2.5 Add the listing to `check_github_api`

## 3. Frontend

- [x] 3.1 Run `npm run api:sync`
- [x] 3.2 Show the note in `RelevantIssues` and on the issue page with one shared text; tests with and without a date

## 4. Checks and release

- [x] 4.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build. When `tests/test_sample.py` fails, run `export_sample`
- [x] 4.2 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
