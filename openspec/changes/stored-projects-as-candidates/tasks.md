## 1. Discovery

- [x] 1.1 Add `stored_match` to `DiscoverySource` with a reversible migration
- [x] 1.2 Add `DISCOVERY_STORED_MATCHES` with a system check and `.env.example`
- [x] 1.3 Rank the stored projects and record the best before pruning; record their number in the job metadata; tests for every scenario, a retried run and a missing scoring configuration
- [x] 1.4 Measure the time and memory of the ranking on the local database (under 5 seconds) and note it in `design.md`

## 2. Judge before release

- [ ] 2.1 Make one blind sheet of up to 20 stored and 20 pool projects for one real profile, in the gitignored `judging/` (`project_sheet --compare stored`)
- [ ] 2.2 The owner grades it; record only the totals in `design.md`. Stop here when the rule in D7 is not met

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build. When `tests/test_sample.py` fails, run `export_sample`
- [x] 3.2 Run `npm run api:sync` (the candidate source is an enumeration in the schema)
- [x] 3.3 Release housekeeping (CLAUDE.md §8); move "Use the projects we already analyzed" to "Shipped" in `ideas.md`
