## Context

`DataSection` and `DisconnectSection` are self-contained: their hooks hold the requests, the
navigation and the "one at a time" rule. `AppShell` renders them last and redirects to onboarding
without a completed sync. `SignedInLayout` wraps every signed-in page, onboarding included.

## Goals / Non-Goals

**Goals:** reachable from every signed-in page; no change to what the actions do.

**Non-Goals:** new components or styles; the header of the redesign.

## Decisions

**D1. Path `/app/account`.** Under `/app`, so the return path after sign-in accepts it without a
change on either side. A user without a completed sync still lands on onboarding after signing in, as
for every other page.

**D2. Move, do not copy.** The dashboard loses both sections. Two places would need two sets of tests
and texts. `DataSection` is split so that other devices get their own section and heading.

**D3. The page asks for nothing.** The username comes from the identity the layout already passes on.
There is no loading or error state to add.

**D4. A text link "Account" in the header.** The username is hidden at phone width, so it cannot be
the link's only name. The redesign keeps the right side of the header for the account, so the place
stays the same.

## Risks / Trade-offs

- [Users look for the controls on the dashboard] → The header link is visible on every page, and the
  privacy page names the new place.
- [README screenshots show the old header] → Retake them in this change.
