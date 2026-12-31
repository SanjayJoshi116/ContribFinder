## 1. Report

- [x] 1.1 Add the three simple orders (D1 to D4) with tests on a small dataset, also without a search rank and twice with the same result
- [x] 1.2 Print them and add them to the JSON report (D6); test that verdict and `--write-baseline` are unchanged
- [x] 1.3 Add `--signals` (D5) with tests for a signal without effect and one that matters for one developer

## 2. Checks and release

- [x] 2.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [x] 2.2 README "Evaluating a ranking change" with the current figures; release housekeeping (CLAUDE.md §8); move the ideas to "Shipped" in `ideas.md`
