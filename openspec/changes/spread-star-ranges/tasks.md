## 1. Queries

- [x] 1.1 Add the lowered ceiling to the plan; tests for every scenario, a narrow band and that the number of requests is unchanged
- [x] 1.2 Record `lowered` with the yield of each request and add it to the discovery report; tests, also with an older run
- [x] 1.3 Test that a stored plan without the field loads and that keyword searches are unchanged

## 2. Judge before release

- [ ] 2.1 Collect the finds of the full and the lowered plan for one real profile, without writing to the pool, and make one blind sheet of 40 in the gitignored `judging/` (`project_sheet --compare ceilings`)
- [ ] 2.2 The owner grades the sheet; record only the totals in `design.md`. Stop here when the rule in D6 is not met

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build. When `tests/test_sample.py` fails, run `export_sample`
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move "Look below the top edge of each star band" to "Shipped" in `ideas.md`
