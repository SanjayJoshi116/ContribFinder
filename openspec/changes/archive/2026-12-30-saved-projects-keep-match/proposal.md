## Why

A saved project that is no longer recommended loses its label and reasons, and the page says "it no longer fits your latest profile or the project changed". That can be untrue: a candidate also leaves the pool because no search has found it for 30 days or because the pool is full, or it is below the first 50. The user is told that a good project stopped fitting.

## What Changes

- Every generation of recommendations also ranks the user's saved projects that are not candidates, and keeps label and reasons with the saved entry. They do not enter the recommendations.
- The saved list shows them for a project that is not recommended, and says what is known: it still matches, it does not match, a rule excludes it (for example because it is archived), or only that it is not in the current recommendations.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendation-feedback`: the saved list keeps the match and states the real cause.

## Impact

- Backend: three fields on `SavedRepository` (one reversible migration), `RecommendationService`, `load_repositories`, the saved serializer.
- API: `GET /api/v1/saved` gains fields (OpenAPI stays `2.0.0`); generated types.
- Frontend: `SavedPage.tsx`.
- Privacy: the entry holds a label and reasons derived from the profile. They are deleted with it; the privacy page names them.
- GitHub requests, scoring, order of recommendations: none.
- `act-on-search-results` builds on this change.
