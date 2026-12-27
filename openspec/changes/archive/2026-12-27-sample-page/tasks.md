## 1. Generator

- [x] 1.1 `services/evaluation/sample.py`: persona to sample content through `rank_pool` and `explain.reasons` (D3, D4); refuses a real developer
- [x] 1.2 Command `export_sample`; write and commit `sample.json`; exclude it from Prettier
- [x] 1.3 Tests: the committed file is current (the message names the command), all three labels present, no score, no owner, a real developer refused

## 2. Page

- [x] 2.1 Narrow the properties of `MatchSummary` (D5); `SamplePage` and the route `/sample`
- [x] 2.2 "See a sample" on `LandingPage`; sign-in button on the sample page
- [x] 2.3 Tests: every page scenario; opening it asks for no sample data; a signed-in user can open it too

## 3. Checks and release

- [x] 3.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format, typecheck, build
- [x] 3.2 README: the sample page, and rewriting it after activating a configuration; the command in CLAUDE.md §6
- [x] 3.3 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
