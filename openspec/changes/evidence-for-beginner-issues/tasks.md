## 1. Backend

- [x] 1.1 Require a label or documentation vote for beginner in `classify.difficulty`; tests for both scenarios and for the existing ones
- [x] 1.2 Check that `core.E040` and `core.W004` still describe the possible votes

## 2. Frontend

- [x] 2.1 Leave an unknown difficulty out of `RelevantIssues`; tests with and without an estimate

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build. When `tests/test_sample.py` fails, run `export_sample`
- [ ] 3.2 Accept and release with `match-issues-by-content` (its tasks 4.2 and 4.3)
