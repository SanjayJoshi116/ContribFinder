## 1. Texts

- [x] 1.1 Name the experience level in "Derived developer profile" on the privacy page, with a test
- [x] 1.2 Name only skills at `WELL_EVIDENCED` or above in the summary, with tests at 0.5 and just below
- [x] 1.3 Show "last seen <year>" on skills older than a year (pure function in `evidence.ts`, with tests for the three scenarios)

## 2. Leftovers

- [x] 2.1 Remove `first_observed_at` with a reversible migration, and its use in the analysis, admin and tests
- [x] 2.2 Remove `implies_interests` from the catalog definition and entries

## 3. Check and release

- [x] 3.1 Run backend and frontend tests, lint, format and types; regenerate `/sample` only if `tests/test_sample.py` fails
- [x] 3.2 Update `ideas.md`, `CHANGELOG.md`, `features.txt`, versions, `CLAUDE.md` §7 and `CLAUDE_HISTORY.md`
