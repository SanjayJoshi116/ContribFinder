## Why

Repositories that only idle users have in their pool are still refreshed. Issues go stale after 6
hours, so one idle user with a full pool (300) can cause about 1,200 refreshes a day. The background
task can queue 4,800 a day (50 every 15 minutes), so about four such users could fill it and delay
the refreshes of people who use the app. Those refreshes also use the shared GitHub quota.

## What Changes

- The periodic refresh leaves out repositories whose developers are all deactivated or cannot have a
  session. This is the rule the recommendation freshness run already uses.
- They are still marked stale, so when such a user signs in again, the next run (within 15 minutes)
  can pick them, oldest first.

Not included: removing repositories or pools of idle users, a refresh at the moment of sign-in, and
changes to the age limits.

Measured on 2026-12-26: this installation has one user, none idle, and all 40 pooled repositories
belong to an active one. It saves nothing here today; it matters once several people use the app.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-analysis`: the background refresh covers only pools of users who can have a session.

## Impact

- Backend: `services/repositories/backlog.py`, `services/ranking/freshness.py` (the shared rule moves
  out of it), a small `services/sessions.py`.
- No API, frontend, migration, setting or ranking change. A returning user's recommendations use the
  stored data until the refreshes have run.
- Independent of the other changes. `session-renewal` builds on the shared rule.
