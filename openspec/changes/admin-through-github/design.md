## Context

The admin is Django's own at `/admin/`. An address of the admin without access redirects to `admin:login`, a plain Django page outside the API framework and its limits. `GitHubCallbackView` creates a normal Django session, which the admin accepts for `is_staff` users. Users from GitHub have no usable password. The admin is needed: it is the only way to deactivate a user.

## Goals / Non-Goals

**Goals:** no password to guess; one way to sign in.

**Non-Goals:** single permissions for staff (everyone gets all), a second factor besides GitHub's, a switch that removes the admin, a shorter session for staff, removing password support from the user model (tests, `logout-others`).

## Decisions

**D1. `config/urls.py` serves `admin/login/` itself, before the admin's own addresses.** Signed out: redirect to `auth-github`. Signed in as staff: redirect to the admin. Signed in otherwise: `PermissionDenied`. The same for GET and POST, so nothing reads a password.
Alternative: limit attempts on Django's page and record failures. That needs its own limit, audit entries and tests, and keeps a password that somebody has to choose and store.

**D2. After the sign-in the user lands on the app, not on the admin.** The return path accepts only pages under `/app` (`_app_path`), and it should stay that strict. Returning to the admin would also loop for a user who is not staff: refused, sent to GitHub, which confirms at once, and back. Staff open `/admin/` a second time after signing in.

**D3. A command `staff_access --github-username NAME [--remove]`** that calls `services.accounts.set_staff`. It sets `is_staff` and `is_superuser` together, since staff without permissions see an empty page. The account is found by the stored GitHub name, and the command prints the GitHub ID, because names can change hands.
Alternative: a list of GitHub IDs in the settings. It needs a restart for each change and leaves no audit entry.

**D4. Two audit actions, `staff_granted` and `staff_removed`,** with `via: "command"`.

## Risks / Trade-offs

- [A stolen GitHub account of a staff member opens the admin] → The owner decides; two-factor sign-in on that account is the protection, and the README says so.
- [GitHub is down] → A staff member with a session keeps it; otherwise `manage.py` on the server.
- [A staff session lasts as long as any other: 14 days, up to 90 when used] → The same as in the app. "Sign out other devices" and `--remove` end it.
- [A password account in another installation is locked out] → None is known. That person signs in with GitHub and gets access by the command.

## Migration Plan

Deploy, sign in with GitHub, run the command. Undo: revert; Django's login page returns.
