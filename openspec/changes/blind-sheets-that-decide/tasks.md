## 1. Sheet

- [x] 1.1 Leave out projects changed since the list was made and return their number (D3); tests for a closed, an assigned and a newly analyzed issue, and that an issue that is "not ready" stays
- [x] 1.2 Draw rows from the two sides only (D2) and adapt the tests of the key
- [x] 1.3 Refuse an existing path in `benchmark_sheet` (D5), with a test that the file keeps its content

## 2. Answer

- [x] 2.1 Add the interval for independent groups to `bootstrap.py` and use it in `read_grades` and the command (D1); tests for better, worse, cannot tell, 9 grades and the same result twice

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [ ] 3.2 Update README "Judging issues", the K-9 row in `Bug_Backlog.md` and task 4.2 of `match-issues-by-content` with the owner's answer to the open question
- [ ] 3.3 Archive after `match-issues-by-content`, which adds the requirement changed here. Release housekeeping (CLAUDE.md §8); move the ideas to "Shipped" in `ideas.md`
