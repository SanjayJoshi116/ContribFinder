## Why

`/admin/login/` takes a password without any limit, and failed attempts are not in the audit trail. It is the only password in the app, and it opens every user's data. The GitHub sign-in is already limited and audited, and the admin accepts its session. So the password page can go, instead of getting a second protection.

## What Changes

- **BREAKING**: the admin has no password sign-in any more. Its login page leads to the GitHub sign-in; a signed-in user who is not staff gets a refusal.
- A command makes a GitHub user staff, or takes that away again. Both are in the audit trail.
- Local installations are not affected in practice: there is no staff account yet.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `github-authentication`: how staff sign in, and how a user becomes staff.

## Impact

- Backend: `config/urls.py`, one small view, one management command, `services/accounts.py`, two audit actions (one reversible migration of choices).
- Privacy page: the audit entry already covers account events; no new data.
- Operation: the admin can only be reached while GitHub sign-in works, and with the GitHub account of a staff member. `manage.py` on the server works without it.
- Needs the owner's decision first, because the security of the admin then depends on those GitHub accounts.
