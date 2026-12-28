## 1. Report

- [x] 1.1 The annotation in `load` and the field on `Event`, false by default (D1, D2)
- [x] 1.2 The count per configuration in `build`, `ConfigRows` and `as_dict` (D3, D4)
- [x] 1.3 The line per configuration and the explanation in the `feedback_report` command
- [x] 1.4 Tests: every scenario of the delta, those about times through `load` with stored rows; a renamed repository; the command's output and JSON

## 2. Checks and release

- [x] 2.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [x] 2.2 Release housekeeping (CLAUDE.md §8, and the `feedback_report` lines in CLAUDE.md §6 and README); move the idea to "Shipped" in `ideas.md`
