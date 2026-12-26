## Why

Staff can delete or rename a user in the admin and so skip revocation, anonymization and cleanup.
Deactivated users keep a live GitHub token, audit entries are kept forever, an old encryption key can
never be dropped safely, and recommendations are regenerated for people who cannot see them.

## What Changes

- **Admin:** users who sign in with GitHub cannot be deleted or renamed there. Two actions,
  deactivate and reactivate, replace the plain `is_active` checkbox for them.
- **Deactivation** cancels the user's jobs, revokes and deletes the GitHub credential, ends every
  session, keeps the data, and is audited. After reactivation the user signs in again.
- **Audit retention:** address hashes are removed after 90 days and failed sign-ins deleted after 90
  days, daily. Both periods are settings, and the privacy page states them. The owner confirmed
  90 days for both on 2026-12-26.
- **Key rotation:** a command re-encrypts stored GitHub credentials with the newest key and says
  whether the old key can be dropped.
- **Idle users:** the periodic freshness run skips deactivated users and users whose last sign-in is
  older than the session lifetime. Signing in starts a generation when one is due.

Not included: deleting dormant accounts, reducing repository refreshes for idle users (measure
first), extending sessions on use (it would break the idle rule), a staff view of users' data.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `github-authentication`: new requirements for staff changes to users, deactivation and key rotation.
- `data-controls`: a new requirement for audit retention.
- `recommendation-engine`: the freshness run covers only active users who can have a session, and
  sign-in catches up.

## Impact

- Backend: `accounts/admin.py`, `accounts/models.py` (audit actions, one migration),
  `accounts/tasks.py`, `accounts/views.py`, `services/accounts.py`, `services/audit.py`,
  `services/crypto.py`, `services/ranking/freshness.py`, a command in `github/`, settings, system
  checks, `.env.example`, the beat schedule.
- Frontend: two texts on `PrivacyPage.tsx`. API: no change.
- Ranking: scores and order do not change, only when a generation runs.
- Ship after `expiring-github-tokens`: rotation and deactivation must cover its refresh token.
