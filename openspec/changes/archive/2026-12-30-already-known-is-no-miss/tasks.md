## 1. Report

- [x] 1.1 Leave outcomes that end with an `already_know` dismissal out of every share (D1, D3); tests: alone, after opening, undone, other reasons unchanged, two configuration versions, minimum number of outcomes, label rows and calibration
- [x] 1.2 Name the exception in the explanation the command prints and in the texts of README and CLAUDE.md §6 on the report, where they describe the share (D2); test
- [x] 1.3 Group outcomes by repository instead of by its name at the time, so that an undo after a rename is found; test

## 2. Checks and release

- [x] 2.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [x] 2.2 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
