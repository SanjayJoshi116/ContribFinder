## Why

The reasons for hiding a project sit behind a small arrow next to Dismiss, and once a project is hidden no reason can be added. The hidden list shows only a name, so weeks later nobody knows what `owner/name` was, and "Restore one to let it come back" promises more than is true: a restored project returns only if it still fits.

## What Changes

- The notice after hiding asks for the reason, with four optional buttons next to Undo. The menu next to Dismiss goes away.
- The hidden list lets the user add or change the reason at any time.
- A hidden entry shows the project's description, when it was hidden and a link to GitHub, and the page says that a restored project returns only if it still fits.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendation-feedback`: the reason is given after hiding; content of the hidden list.

## Impact

- Backend: one service function and `PATCH /api/v1/dismissed/{repository_id}`. No migration.
- API: additive (OpenAPI stays `2.0.0`); generated types. The dismiss requests keep their optional reason for API clients; the app no longer sends it.
- Frontend: `RecommendationActions.tsx` (the menu, about 100 lines, is removed), `SavedPage.tsx`; the search page uses the same notice.
- GitHub requests, scoring: none.
- After `act-on-search-results`, whose search page uses the same controls.
