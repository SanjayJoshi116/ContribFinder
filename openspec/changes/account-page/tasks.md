## 1. Page

- [x] 1.1 `AccountPage` with the three sections; "Other devices" split out of `DataSection`; route `/app/account` (D1, D2)
- [x] 1.2 "Account" link in `SignedInLayout`; remove both sections from `AppShell`
- [x] 1.3 `PrivacyPage` texts ("dashboard" becomes the account page, twice) and README "Your data"

## 2. Tests

- [x] 2.1 Component tests: every scenario, from the dashboard and from onboarding with a failed sync; the dashboard has none of the controls; move the existing tests of these sections to the page
- [x] 2.2 `e2e/data.spec.ts` opens `/app/account`; run `npm run e2e` (browser flow changed)

## 3. Checks and release

- [x] 3.1 In parallel: frontend test, lint, format, typecheck, build; backend `test_privacy_coverage.py`
- [ ] 3.2 Retake the README screenshots that show the header or the end of the dashboard
- [x] 3.3 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
