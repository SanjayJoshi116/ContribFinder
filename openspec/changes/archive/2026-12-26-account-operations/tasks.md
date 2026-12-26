## 1. Admin and deactivation

- [x] 1.1 `deactivate_user` and `reactivate_user` in `services/accounts.py`; audit actions, the migration and allowed metadata (D2)
- [x] 1.2 `UserAdmin` subclass: read-only `username` and `is_active`, no delete for `gh_` users, no bulk delete, the two actions with a confirmation message (D1)
- [x] 1.3 Tests: every scenario of "Staff changes to GitHub users" and "Deactivating a user", including a posted deletion, a staff account, and a failing audit write that leaves everything as it was

## 2. Idle users

- [x] 2.1 `due_profiles` filters by `is_active` and `last_login`, and can be limited to one user (D5); the user factory sets `last_login`
- [x] 2.2 The callback starts a due generation after `login()`; an error is logged and never fails the sign-in
- [x] 2.3 Tests: the new scenarios, the exact boundary, a user without `last_login`, a first sign-in (initial sync only); existing freshness tests still pass

## 3. Audit retention

- [x] 3.1 The owner confirms the periods (90 days for both, 2026-12-26)
- [x] 3.2 Two settings with system checks and `.env.example`; the cleanup in `services/audit.py`, its task and beat entry
- [x] 3.3 Tests for each scenario; "Audit entries" on `PrivacyPage.tsx` with its test

## 4. Key rotation

- [x] 4.1 `services/crypto.py`: whether the newest key reads a value, and re-encryption; the service and the `rotate_token_encryption` command (D4), covering access and refresh tokens
- [x] 4.2 Tests for each scenario; output holds no credential or ciphertext
- [x] 4.3 README "Secrets": the full rotation, step by step, including the wait before dropping the old key

## 5. Checks and release

- [x] 5.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format, typecheck, build; `npm run api:sync` shows no change
- [x] 5.2 Release housekeeping (CLAUDE.md §8); move the ideas to "Shipped" in `ideas.md`
