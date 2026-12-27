## 1. Backend

- [x] 1.1 `SESSION_MAX_AGE_SECONDS` (90 days) with a system check (D5) and `.env.example`
- [x] 1.2 The callback records the sign-in time; `services/sessions.renew` (D2 to D4); `MeView` calls it
- [x] 1.3 Tests: every scenario, the one-day boundary, the cookie's new lifetime, an old session and a staff session without a sign-in time, logging out during a renewal, `last_login` moves only on a renewal, sign-out of other devices keeps the end
- [x] 1.4 Tests: the freshness run and the repository backlog cover a user with a renewed session

## 2. Texts

- [x] 2.1 `PrivacyPage`: sign-in sessions last until sign-out, 14 days without use, or 90 days at most; its test

## 3. Checks and release

- [x] 3.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format, typecheck, build; `npm run api:sync` shows no change
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
