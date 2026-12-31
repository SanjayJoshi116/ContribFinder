## Context

The four settings are `SESSION_COOKIE_AGE`, `SESSION_MAX_AGE_SECONDS`, `AUDIT_ADDRESS_RETENTION_DAYS` and `AUDIT_FAILED_SIGN_IN_RETENTION_DAYS`. `PrivacyPage.tsx` is static text. `test_privacy_coverage.py` already reads that file for the categories. The app calls no GitHub address that needs a scope.

## Goals / Non-Goals

**Goals:** what the pages promise cannot be changed by a setting without notice.

**Non-Goals:** serving the periods to the page through the API; removing the scopes setting; checking the scopes GitHub granted.

## Decisions

**D1. A list of allowed scopes, not of forbidden ones.** GitHub adds scopes, and an unknown one should be refused. The check is a system check error (`core.E062`), so `npm start` shows it too, through `runserver`.
Alternative: remove the setting. Simpler, but the project rules name it as configurable, and `read:user` is harmless.

**D2. The stated periods are one table in `core/checks.py`** (setting, value, wording such as "14 days"). The check compares the settings with it (warning `core.W006`); the test compares it with the page and with the defaults in the settings. Each wording is looked up in the entry it belongs to, because "90 days" appears several times on the page.
Alternative: the page asks the API for the periods. The page is public and static, and it would need an address, a loading state and an error state for numbers that never change.

## Risks / Trade-offs

- [The test looks for exact words, so rewording the page can break it] → Wanted: someone then looks at the periods again.
- [A deployment that changes a period sees the warning at each start] → `SILENCED_SYSTEM_CHECKS` can silence it once the page is changed.
