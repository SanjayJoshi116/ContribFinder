## 1. Backlog

- [x] 1.1 Widen `pooled()` to saved projects and add the rule for queuing; correct the docstrings
- [x] 1.2 Tests for the new scenarios and for a released name of a saved project; check that the existing backlog tests pass unchanged

## 2. Discovery

- [x] 2.1 Leave dismissed candidates out of the cap, the recorded size and bands, and the analysis plan
- [x] 2.2 Tests for the three scenarios, including a restore followed by a generation

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build. When `tests/test_sample.py` fails, run `export_sample`
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move "Keep saved projects fresh" and "Dismissed projects give up their place" to "Shipped" in `ideas.md`
