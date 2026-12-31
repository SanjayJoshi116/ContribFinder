## 1. Command

- [x] 1.1 Take the safe write out of `core.reports.write_json` as a function for text and use it in both
- [x] 1.2 Add reading and rewriting a whole sheet with one changed grade to `sheet.py`; tests that guide, columns, notes, quoted lines and the byte order mark survive
- [x] 1.3 Add `judge_sheet` (D2, D4, D6); tests for every scenario with a project and an issue sheet
- [x] 1.4 Test a locked and a changed file (D5)

## 2. Checks and release

- [x] 2.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [ ] 2.2 Grade three rows of a copied sheet through `npm run manage` on Windows, stop with `q` and with Ctrl+C, and continue
- [x] 2.3 README (both judging sections, also that a contributor who runs the app can judge their own list this way and send only the results) and CLAUDE.md §6; release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
