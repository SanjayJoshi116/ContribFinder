## Why

A session ends 14 days after sign-in, however often the app is used. Someone who opens ContribFinder
every day is signed out every two weeks, sometimes in the middle of something. Signing in again is
usually one click, so this is a comfort, not a gap.

## What Changes

- Using the app renews the session, at most once a day: it then lasts 14 more days.
- A session never lasts longer than 90 days after the sign-in that started it.
- Background work treats a renewed session like a sign-in, so an active user's recommendations and
  repositories stay fresh.
- The privacy page states both periods.

This replaces a rule from 0.12.82, where sessions have a fixed end on purpose. The reason was that the
background jobs derive "can have a session" from the last sign-in; this change keeps that true.

Not included: a "remember me" choice, a list of sessions, and renewal by background requests.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `github-authentication`: sessions are renewed by use, up to a fixed limit.
- `recommendation-engine`: the freshness run also covers users whose session was renewed.

## Impact

- Backend: `accounts/views.py`, `services/sessions.py`, one setting with a system check,
  `.env.example`.
- Frontend: one text on `PrivacyPage.tsx`. No API change and no migration.
- Security: a stolen session cookie can stay valid for up to 90 days instead of 14 while it is used.
  Signing out other devices, disconnecting and deactivation still end it at once.
- Ship after `idle-repository-refreshes`, which creates `services/sessions.py`.
