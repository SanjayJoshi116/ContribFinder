## 1. Fixture

- [x] 1.1 The owner installs `axe-core` as a development dependency of `apps/frontend` (`npm install --save-dev axe-core --allow-remote=all`; the local npm settings leave this to the owner)
- [x] 1.2 Turn `policyViolations` into `pageProblems` (D1); adapt `policy.spec.ts`; take the 404 in the test of the missing recommendation
- [x] 1.3 Add the test with an uncaught error (D2)

## 2. Every page

- [x] 2.1 Add `e2e/pages.ts` with every page, its seeded user and how to reach the detail pages; Vitest test against `routes.tsx` (D4)
- [x] 2.2 Add `e2e/pages.spec.ts` (D3, D5); see it fail for A11Y-1 to A11Y-4 (each fix taken back once, 2026-12-31: all four reported)

## 3. Fixes

- [x] 3.1 Fix A11Y-1 to A11Y-4 (D6)

## 4. Checks and release

- [x] 4.1 Run in parallel: frontend test, lint, format check, typecheck, build; `npm run audit:deps`. Then `npm run e2e`
- [x] 4.2 README "End-to-end tests" and CLAUDE.md (`policyViolations` is named in §6): what fails a test, how to expect a problem, where a new page goes
- [x] 4.3 Release housekeeping (CLAUDE.md §8); mark A11Y-1 to A11Y-4 as fixed; move the ideas to "Shipped" in `ideas.md`
