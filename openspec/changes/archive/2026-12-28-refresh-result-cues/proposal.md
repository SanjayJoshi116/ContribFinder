## Why

A refresh takes some minutes and ends without a word. A user who looked at another tab does not learn that it
is done, and one who comes back sees a list that is simply different, with nothing to show which projects are
new.

## What Changes

- A recommendation that first appeared since the last completed sync started is marked "New" on its card and
  on its detail page. Nothing is marked after the first run.
- While the user is in another tab, the tab title follows the refresh: working, then ready.
- To make that possible, the status of an active job is polled in a hidden tab too, more slowly.

Not included: a count of what changed, a filter for new projects, new skills, browser notifications and a title
per page. The order of the recommendations does not change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendations-view`: a new requirement for new recommendations.
- `web-client`: a new requirement for the tab title during a refresh.

## Impact

- Backend: `Recommendation` (one nullable column, `recommendations.0007`), `services/ranking/service.py`,
  `recommendations/api.py` and `serializers.py`.
- Frontend: `RecommendationCard`, `RecommendationDetailPage`, the three pipeline status queries, a small title
  hook used by the dashboard and onboarding.
- API: one field added; the OpenAPI schema is regenerated.
- Independent of the other changes.
