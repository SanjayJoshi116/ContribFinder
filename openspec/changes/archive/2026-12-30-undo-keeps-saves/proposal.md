## Why

Hiding a saved project also removes the save. Undo, or Restore weeks later, takes back only the hiding, without saying so, and the project can come back marked "New" seconds after the user hid it. "Remove" on the saved page has no way back at all: a project that is no longer recommended cannot be saved again anywhere, so one wrong click loses it.

## What Changes

- Restoring a hidden project (Undo or Restore) saves it again with its first save time if it was saved when it was hidden, and the feedback report counts that save again.
- A restored project is not marked as new.
- "Remove" on the saved page asks first when the project is not recommended, because it could not be saved again.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendation-feedback`: restoring brings the save back; removing asks first where it cannot be undone.
- `recommendations-view`: a restored project is not new.

## Impact

- Backend: one field on `DismissedRepository` (one reversible migration), `services/feedback.py`, `RecommendationService._persist`.
- Frontend: `SavedPage.tsx`, `useRestore`, the confirmation of the account page moved to `components/`.
- API, GitHub requests, scoring and order: none.
- Privacy: the hidden entry also holds when the project was saved, deleted with it; the category "Saved and hidden projects" covers it.
- After `saved-projects-keep-match` (migration order, and the cause shown for a project that is not recommended).
