## 1. Analysis

- [x] 1.1 Leave fenced code blocks and version lines out of the body in `technologies.detect`; tests for every scenario, a table row, a list item and a heading
- [x] 1.2 Add the words for "help wanted" and bump `ISSUE_TAXONOMY_VERSION`; tests, also for "waiting for contributor"

## 2. Matching

- [x] 2.1 Pass the main language from `rank_pool` to `match_issues` and use it for labeled issues without a technology; tests for every scenario
- [x] 2.2 Add the reason type `language` to the serializer; run `npm run api:sync`; test that the project reason does not count it as a mention
- [x] 2.3 Confirm that `evaluate_ranking` gives the recorded baseline

## 3. Blind sheet

- [x] 3.1 Add the sheet, the key and the evaluation of grades in `services/evaluation/issue_sheet.py` with the command `issue_sheet`; tests for every scenario
- [x] 3.2 Describe it in `README.md` next to "Judging real developers"

## 4. Checks and release

- [x] 4.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build. When `tests/test_sample.py` fails, run `export_sample`
- [ ] 4.2 Once `evidence-for-beginner-issues` and `issues-not-ready-to-start` are coded and before any refresh or generation with the new code: write the sheet and let the owner grade it. Accept when the mean of "only now" is not lower than that of "only before"
- [ ] 4.3 Release housekeeping (CLAUDE.md §8) for the three changes together; record the grades in `CLAUDE_HISTORY.md`; move the ideas to "Shipped" in `ideas.md`
