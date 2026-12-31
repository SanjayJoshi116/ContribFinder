## 1. Record

- [x] 1.1 Add `holdout-uses.json` with the three old uses, and reading, checking and adding an entry (D1, D4, D6), with tests
- [x] 1.2 Add `--record-holdout` and refuse an unused holdout without it (D2, D3); tests for every scenario

## 2. Activation

- [x] 2.1 Read the record in `services/ranking/activation.py` (D5); tests: passed, failed, missing, other active version, forced; adapt the existing activation tests

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [x] 3.2 README "Evaluating a ranking change" and CLAUDE.md §6 and §7; release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
