## Why

A result of the GitHub search can only be opened on GitHub, and the next search replaces it. It cannot be saved or hidden, because both actions need a recommendation, and it says "3 relevant issues" without a way to see which, although the search has matched them.

## What Changes

- Results of the user's latest search can be saved and hidden, with the same reasons and undo as recommendations.
- A result lists its matching issues with links to GitHub.
- The search page says how many results the user has hidden since, instead of claiming that nothing matched.

A search still changes neither the candidate pool nor the recommendations. Saving or hiding is the user's own action.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `keyword-search`: issues, saved state and hidden count in the results; actions on the page.
- `recommendation-feedback`: saving and hiding by repository, for search results.

## Impact

- Backend: one field on `KeywordSearchResult` (one reversible migration), `services/feedback.py`, two endpoints.
- API: `POST /api/v1/saved/{repository_id}`, `POST /api/v1/dismissed/{repository_id}` and new fields in `GET /api/v1/keyword-search`; additive (OpenAPI stays `2.0.0`); generated types.
- Frontend: `SearchPage.tsx`, the save and dismiss controls.
- GitHub requests, scoring: none.
- Order: after `saved-projects-keep-match`. Without it the saved page would say that a saved result "no longer fits", although it was never recommended.
