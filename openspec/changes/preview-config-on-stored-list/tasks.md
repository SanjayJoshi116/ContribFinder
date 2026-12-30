## 1. Command

- [x] 1.1 Add the comparison of two ranked lists (D2, D3) with unit tests: entering, leaving, moved, label changed, equal lists, equal contributions, an empty list
- [x] 1.2 Add `preview_config` (D1, D4) with tests: stored version, file, unknown version, invalid file, user without a profile, no candidates, hidden projects left out, no row changed, JSON file
- [x] 1.3 Test that the list for the active configuration equals what a generation stores

## 2. Checks and release

- [x] 2.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [ ] 2.2 Run it once on the local profile with `v1-deterministic` against the active configuration. The command needs all migrations applied, and the issue sheet of K-9 comes before any generation
- [x] 2.3 Describe it in README ("Evaluating a ranking change") and CLAUDE.md §6; release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
