## 1. Catalog

- [x] 1.1 Add the three skills and raise the taxonomy version
- [x] 1.2 Tests for the scenarios, and that no existing alias, topic or package changes its skill
- [x] 1.3 Look through the stored projects with the topic `mcp` for other meanings; drop the bare topic if they are not rare
  - 2026-12-29: all of them mean the Model Context Protocol; the topic stays

## 2. Check and release

- [x] 2.1 Run `evaluate_ranking`: no metric changes on any dataset
  - 2026-12-29, v2-deterministic: `benchmark-v1` and all three holdouts unchanged
- [x] 2.2 Compare the stored profiles and recommendations before and after, storing nothing. The owner decides whether the change is released (compared 2026-12-29, design "Context"; owner decided the same day: released without a benchmark win)
- [x] 2.3 Run backend tests, lint, format and types; regenerate `/sample` only if `tests/test_sample.py` fails
- [x] 2.4 Update `ideas.md`, `CHANGELOG.md`, `features.txt`, versions, `CLAUDE.md` §7 and `CLAUDE_HISTORY.md`; note in the README that `reanalyze_profiles` has to run once
