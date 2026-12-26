## Context

- `User` is registered with Django's stock `UserAdmin`. GitHub users are named `gh_<github_id>`, which
  is the sign-in key (`link_github_account`). Staff users from `createsuperuser` have other names.
- `services/accounts.py` already has `_unlink` (delete the credential, queue its revocation).
- A session lasts `SESSION_COOKIE_AGE` from sign-in and is never extended. `login()` sets `last_login`.
- `due_profiles` checks neither `is_active` nor when the user was last here.

## Goals / Non-Goals

**Goals:** every staff action on a GitHub user goes through a service; no new table.

**Non-Goals:** hiding user rows from staff; limiting what a superuser can do in the database.

## Decisions

**D1. Restrict GitHub users only.** For a `gh_` user the admin makes `username` and `is_active`
read-only and refuses deletion. The bulk "delete selected" action is removed, because Django checks
it without looking at each user. Staff accounts keep the stock behaviour. *Alternative:* route admin
deletion through `delete_account`; rejected, since it needs the user's request for the audit entry
and the user can delete the account themselves.

**D2. Deactivation is a service.** `deactivate_user` runs in one transaction: cancel jobs, `_unlink`,
new unusable password, `is_active=False`, audit. The data stays, because deactivation can be undone.
`reactivate_user` only sets the flag and audits. New actions `account_deactivated` and
`account_reactivated`, with `via: "admin"`, and no address hash: it would be the staff member's.
Django's own admin log records who did it.

**D3. Audit retention in one daily task,** beside `clear_expired_sessions`:
`AUDIT_ADDRESS_RETENTION_DAYS` (90) and `AUDIT_FAILED_SIGN_IN_RETENTION_DAYS` (90). Both are
positive integers with a system check. The first run handles the backlog with two statements, which
the index on `created_at` supports.

**D4. Rotation command `rotate_token_encryption`.** For each stored credential: already readable with
the newest key → skip; readable with an older one → re-encrypt; readable with none → count. It
writes only where the ciphertext is unchanged, so a sign-in at the same moment wins, and a row that
changed was just written with the newest key. It prints counts, never values. Queued revocations
also hold ciphertext, so the README says to drop the old key a day later.

**D5. Idle rule from `last_login`.** `due_profiles` keeps users with `is_active` and `last_login`
within `SESSION_COOKIE_AGE`. Nobody else can hold a valid session, so nothing visible gets older. No
`last_login` means never signed in, and is skipped. The callback then calls the same check for the
one user after `login()`, so sign-in and the sweep cannot disagree about what is due. As with the
initial sync, an error there never fails the sign-in. *Alternative:* a separate "last seen" field;
rejected, it adds a write per visit and is no more exact.

## Risks / Trade-offs

- [A returning user first sees old recommendations] → The generation starts at sign-in, reads stored
  data only, and the page refreshes when it finishes.
- [Sessions extended on use later would break D5] → Noted here and in `ideas.md`; that change must
  replace the rule.
- [Deleted failed sign-ins cannot be investigated later] → The period is a setting.
- [Existing tests build users without `last_login`] → The user factory sets it.
