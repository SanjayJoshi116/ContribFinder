## 1. Labels and type

- [x] 1.1 Add the two word lists and `ready` to `services/issues/labels.py`; tests for every scenario, scopes, separators and "progress bar"
- [x] 1.2 Read the type into `IssueData` and store it as `Issue.github_type` with a reversible migration; test with a recorded answer, with and without a type

## 2. Matching

- [x] 2.1 Leave out issues that are not ready in `load_issues`; tests, also that it stays one query

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build. When `tests/test_sample.py` fails, run `export_sample`
- [ ] 3.2 Accept and release with `match-issues-by-content` (its tasks 4.2 and 4.3)
