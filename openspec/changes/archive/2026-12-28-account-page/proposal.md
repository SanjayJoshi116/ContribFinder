## Why

The controls for your data, the GitHub connection and other devices sit at the end of the longest page
in the app. Worse, they exist only there, and the dashboard sends anyone without a completed sync to
onboarding. So a user whose first sync fails, or who has just deleted their GitHub data, cannot
disconnect GitHub or delete their account in the app.

## What Changes

- A new page `/app/account` with three parts: GitHub connection, signed-in devices, your data.
- An "Account" link in the header of every signed-in page, onboarding included.
- The dashboard no longer shows these sections.
- The privacy page and the README name the new place.

Not included: a list of devices or sessions, new account settings, and the visual redesign
(`ideas.md` §18). The page uses today's components and is restyled with the others later.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-client`: a new requirement for the account page; the control to sign out other devices moves.
- `data-controls`: the deletion controls are on the account page and need no completed sync.

## Impact

- Frontend only: a new route and page, `SignedInLayout`, `AppShell`, `DataSection`,
  `DisconnectSection`, `PrivacyPage`.
- Browser test: `data.spec.ts` opens the new page.
- No API, backend or migration change.
- Independent of the other changes.
