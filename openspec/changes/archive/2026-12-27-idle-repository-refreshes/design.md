## Context

`backlog.queue_batch` picks from `pooled()`: repositories in any candidate pool. `due_profiles` in
`services/ranking/freshness.py` already leaves out users who are deactivated or whose `last_login` is
older than `SESSION_COOKIE_AGE`.

## Goals / Non-Goals

**Goals:** one definition of "can open the app" for both background jobs; no new state.

**Non-Goals:** a more exact rule. Someone who logged out yesterday still counts as able to have a
session for up to 14 days, as in the freshness run.

## Decisions

**D1. One rule in `services/sessions.py`.** A function returns the users who are active and signed in
within the session lifetime. `due_profiles` and the backlog use it. The module imports only the user
model and settings, so neither caller gets an import cycle.

**D2. Restrict what is queued, not what is marked.** `mark_stale` costs no GitHub request. Leaving it
alone means that a returning user's repositories are already STALE: the next backlog run takes them
first, because it orders by the time of the last transition. Skipping them in `mark_stale` too would
add up to an hour.

**D3. The restriction applies to the `waiting` part of `queue_batch` only:** STALE, DISCOVERED and
FAILED. Recovering an abandoned claim repairs state, and a released name fixes a wrong name; both are
rare and stay as they are. `pooled()` itself does not change.

**D4. No refresh at sign-in.** The backlog runs every 15 minutes, so an extra trigger in the sign-in
path is not worth its failure cases. The sign-in still starts a generation when one is due.

## Risks / Trade-offs

- [A returning user first sees older issues and activity] → The refreshes start within 15 minutes and
  the freshness run then regenerates. A full pool of 300 takes about 90 minutes.
- [A slower query] → One more `Exists` on `RepositoryCandidate`; check the plan with
  `EXPLAIN` on seeded data.
