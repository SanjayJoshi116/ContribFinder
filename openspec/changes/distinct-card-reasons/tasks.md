## 1. Reason texts

- [x] 1.1 Leave HTML and CSS out of `_skill` and of "also uses" in `_language` when another technology is named (D4); tests: with others, only markup, markup as a learning goal, detail unchanged
- [x] 1.2 Run `npm run manage -- export_sample` and commit `sample.json` if it changed

## 2. Card

- [x] 2.1 Add `cardReasons` (D2) with unit tests for every scenario, for fewer than three reasons and for none
- [x] 2.2 Use it in `MatchSummary`; let the issue reason link to the relevant issues on the recommendation card and keep the footer's count only without that reason (D3); do the same for the count on the search result, without a link; tests, including focus on the section after the link
- [x] 2.3 Update the browser test in `e2e/dashboard.spec.ts` that follows the count

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build. Then `npm run e2e`
- [ ] 3.2 Compare the cards of a real list before and after. Starting the new code can generate recommendations again, so the issue sheet of K-9 comes first
- [ ] 3.3 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`; retake the dashboard screenshot
