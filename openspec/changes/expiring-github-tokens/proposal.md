## Why

From 2027-01-05, GitHub gives newly registered OAuth apps only access tokens that expire after 8
hours, together with a refresh token. ContribFinder ignores the refresh token, so anyone who follows
the README with a new app after that date has every sync, discovery and keyword search fail 8 hours
after signing in. Apps registered earlier keep working, and GitHub names no date for them.

## What Changes

- Sign-in stores the refresh token (encrypted) and both expiry times when GitHub sends them.
- Background work renews an expired or nearly expired token by itself. Two jobs never renew the
  same token at once.
- When GitHub refuses a token in the middle of a job because another job renewed it, the request is
  repeated once with the current token.
- When the refresh token has expired or is refused, the user is asked to sign in again, as today.
- Disconnecting, deleting the account and replacing a token renew an expired token first if needed,
  so the access on GitHub is really revoked.
- Tokens that never expire keep working exactly as now.
- README: what the owner of a new or existing OAuth app has to know.

Not included: moving to a GitHub App, requesting the `offline_access` scope, and renewing tokens on
a schedule (a token nobody uses for 6 months runs out, and the user signs in again).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `github-authentication`: new requirements for storing, renewing and revoking expiring credentials.
- `github-data-sync`: a new requirement for a token that is renewed or refused during a job.

## Impact

- Backend: `github/models.py` (four nullable or blank fields, one reversible migration),
  `services/github/oauth.py`, `accounts.py` and `client.py`, a new `services/github/credentials.py`,
  `github/tasks.py`, `github/admin.py`, `services/accounts.py`.
- API and frontend: no change. The existing "access has expired or was revoked" message covers a
  refused refresh.
- No new dependency. Existing users do not have to sign in again.
- Ship before `account-operations`, whose key rotation must cover the refresh token too.
