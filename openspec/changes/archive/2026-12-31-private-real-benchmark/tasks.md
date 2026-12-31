## 1. Privacy

- [x] 1.1 Add `/apps/backend/evaluation/benchmark-v2.json` to `.gitignore` with the reason, and check with `git check-ignore`

## 2. No silent change of the benchmark

- [x] 2.1 Raise `DatasetError` in `selection_dataset` for a recorded but missing and for an unreadable file (D3); tests for every scenario, and one activation with a damaged file

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [x] 3.2 Update README ("Judging real developers", "After building"), CLAUDE.md §6 (committing `benchmark-v2`) and K-1; release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
