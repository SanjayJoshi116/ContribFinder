## Context

Each test that changes data signs in as its own seeded user, one copy per attempt (`MUTATING_USERS`, `signInAs`). The sessions file maps a name to a list of session ids. Tasks run inside the request, and GitHub is unreachable: the revocation of the token fails, is recorded, and the disconnect succeeds (tried: about 0.3 seconds).

## Goals / Non-Goals

**Goals:** the visible promise of each action, seen from the browser: where the user ends, and that the old session no longer opens anything.

**Non-Goals:** what is deleted in the database (backend tests check every table), the texts of the dialogs, whether GitHub got the revocation (`browser-test-sign-in-to-results` adds that).

## Decisions

**D1. The old session is tried again.** Landing on the start page could also be a mere change of page. After each action the test puts the old cookie back and opens `/app`: it must end at the sign-in page.

**D2. "Other devices" gets a true second session.** Copying the cookie into a second browser window would prove little, because the action also replaces the id of the current session. The seed therefore writes a second session of the same user under its own name, `e2e-devices-other`, also one per attempt.

**D3. Cancel is tested once**, on the account deletion: the dialog closes and the account page still works.

**D4. The other untested actions stay untested in the browser**: goals, hidden skills, contributions left out, the reason for hiding, unsave. They can be undone, and component and API tests cover them on both sides.

## Risks / Trade-offs

- [Four more seeded users make the seed slower] → Below a second each; "log out" and the others need no recommendations, but a user of another shape would be one more thing to explain.
