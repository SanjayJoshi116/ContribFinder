## Why

A saved entry shows one reason and the activity, but no issues, although working on one is usually why a project is saved. The saved page is a list to look at, not one to work from.

## What Changes

- A saved project that is recommended shows how many relevant issues it has, linked to them.
- A saved project that still matches but is not recommended lists its relevant issues with links to GitHub, as a search result does.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendation-feedback`: issues of saved projects.

## Impact

- Backend: one field on `SavedRepository` (one reversible migration), `RecommendationService._store_saved`, `feedback.save_result`, the saved serializer and view.
- API: new fields in `GET /api/v1/saved`, additive (OpenAPI stays `2.0.0`); generated types.
- Frontend: `SavedPage.tsx`; the issue list of the search page becomes a shared component.
- GitHub requests, scoring: none. Issues of saved projects are refreshed already.
- After `saved-projects-keep-match` and `act-on-search-results`, which it extends.
