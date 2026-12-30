## Why

The 100 recommended issues are spread over 27 project pages. The filters by type and difficulty only choose projects, so somebody with an hour and a wish to write documentation opens one project after the other. A project page also shows at most five issues without saying that there are more; 14 of 27 have more.

## What Changes

- A page "Issues" lists all relevant issues of the user's recommendations, best first, with filters by type, label and technology.
- The issue page shows the link to the contributing guide and the setup facts, because the user may arrive without having seen the project page.
- The project page says "5 of 14 matching issues" when there are more than it shows.

## Capabilities

### New Capabilities

- `issue-list`: the list of all relevant issues, its endpoint, filters and page.

### Modified Capabilities

- `issue-matching`: project facts on the issue detail endpoint and page.
- `recommendations-view`: the number of matching issues.

## Impact

- Backend: one paginated endpoint `GET /api/v1/issues`, one field on `Recommendation` (one migration), serializers.
- Frontend: one page, one navigation entry, `RelevantIssues.tsx`, `IssueDetailPage.tsx`.
- API: additive; generated types.
- GitHub: no request.
- Order: after `contribution-file-facts` (the guide's address) and `match-issues-by-content`, otherwise the page collects the wrong matches.
