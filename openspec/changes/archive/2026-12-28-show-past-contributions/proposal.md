## Why

Projects a user already contributed to enter their candidate pool first and can be recommended. Nothing on the
card or the detail page says so, so a project the user knows well looks like a new find.

## What Changes

- A recommendation and a saved project whose repository the user has contributed to say "You contributed here
  before", on the recommendation card, the detail page and the saved list.
- The API gives the fact as `contributed` on recommendations and saved projects.

Not included: numbers and dates (the evidence of a skill on the profile has them), keyword search results, hidden
projects, a filter, and any change to which projects are recommended or in what order.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendations-view`: a new requirement for projects the user has contributed to, on recommendations and saved
  projects.

## Impact

- Backend: `repositories/queries.py`, `recommendations/api.py` and `serializers.py`, `feedback/api.py` and
  `serializers.py`. No migration, no GitHub request.
- Frontend: `RecommendationCard`, `RecommendationDetailPage`, `SavedPage`.
- API: one field added in two places; the OpenAPI schema is regenerated.
- Touches the same lines as `refresh-result-cues` (`is_new`): implement it after that change.
