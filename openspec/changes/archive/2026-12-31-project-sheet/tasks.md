## 1. Groups

- [x] 1.1 Make the ranking of stored projects a function of user, profile, time and limit, used by the discovery and the sheet; the tests of `test_stored_matches.py` stay as they are
- [x] 1.2 Let `plan_queries` plan without lowered ceilings; test that the default plan is unchanged
- [x] 1.3 Add both groups (D2, D3) with tests: a project in both, a rejected find, a refused search, an incomplete answer, nothing stored

## 2. Sheet and command

- [x] 2.1 Share sampling and key with the issue sheet and add the columns of D4; tests for every scenario
- [x] 2.2 Add `project_sheet` with writing and `--grades`, refusing to overwrite; test that no row in the database changes

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [x] 3.2 README "Judging projects from discovery" and CLAUDE.md §6; name the command in the open tasks of `stored-projects-as-candidates` and `spread-star-ranges` and in K-8
- [x] 3.3 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
