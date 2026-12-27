## Context

The callback sets a fixed end with `session.set_expiry(datetime)`. The rule "can have a session" (the
freshness run and the repository backlog) reads `User.last_login`. The SPA asks for `/auth/me` when it
loads, and again on window focus once the answer is a minute old.

## Goals / Non-Goals

**Goals:** at most one write a day per session; the background rule stays correct without a new field.

**Non-Goals:** renewing while a tab only polls in the background.

## Decisions

**D1. Renew in `GET /auth/me` only.** It means that a person opened or returned to the app. Renewing
in a middleware would count status polling, and every parallel request would try to write the session.

**D2. The sign-in time lives in the session.** The callback stores it. The new end is the earlier of
"now + `SESSION_COOKIE_AGE`" and "sign-in + `SESSION_MAX_AGE_SECONDS`" (new, 90 days). Sessions from
before the release and staff password sessions have no such time and keep their fixed end, so nothing
has to be migrated.

**D3. `last_login` moves with a renewal.** The background rule then needs no change: a session never
outlives `last_login` + `SESSION_COOKIE_AGE`. The exact sign-in times stay in the audit trail.
Alternative: a new field with a migration and a backfill, for the same result. Set `last_login` with a
query update, so no other field of a stale user object is saved.

**D4. Order of writes.** `last_login` first, then the session. If the second fails, background work
runs a little longer than needed; the other way round, an active user's data could go stale.

**D5. System check:** the limit is a positive integer and not below `SESSION_COOKIE_AGE`.

## Risks / Trade-offs

- [A stolen cookie lives longer] → The 90-day limit, "Sign out other devices", and an HttpOnly, Secure
  cookie. An operator can set the limit to `SESSION_COOKIE_AGE`, which turns renewal off in effect.
- [Two tabs write the same session] → Only when a sign-in is started in another tab at the moment of
  the daily renewal; the sign-in then fails with the usual message and works on the next try.
- [Logging out during a renewal] → The session backend refuses to save a deleted session, so it cannot
  come back; a test covers it.

## Migration Plan

No migration. Rolling back leaves renewed sessions valid until their stored end.
