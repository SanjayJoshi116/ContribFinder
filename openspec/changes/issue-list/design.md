## Context

`RecommendedIssue` rows hold up to five issues per recommendation with an internal score. All scores of a user come from the same configuration, so they can be compared across projects. The issue page already exists and is reachable only through a project.

## Goals / Non-Goals

**Goals:** one place to choose an issue, from stored data.

**Non-Goals:** issues beyond the five kept per project (one big project would fill the list), saving issues, a new design (§18 of `ideas.md`).

## Decisions

**D1. Order: score, then the recommendation's rank, the issue's rank and the id.** The project's match is a tie-breaker only: the user looks for an issue here.

**D2. The list entry is `RelevantIssueSerializer` plus the recommendation.** New facts of an issue then appear in both places. The queryset joins the issue, the recommendation and its repository; the open pull request note reads from that repository.

**D3. Filters with django-filter on `issue__...`:** the type is a column, label and technology are JSON lists (`contains`), as for recommendations. Choices come from the same catalogs. A user has at most 250 rows, so no index is needed.

**D4. No filter by difficulty.** It is unknown for most issues, so it would hide nearly everything.

**D5. `Recommendation.matching_issue_count`, default 0,** set from `match_issues`, which counts before it cuts. 0 for older rows is never higher than the number shown, so nothing is said. Keyword search results do not show issues and get no such field.

**D6. Address and way back.** Route `/app/issues`, filters in the query string. The list passes its search string as navigation state, as the dashboard does; `navigation.ts` learns which list it came from. Without state the issue page leads to the project, as today.

**D7. Query key `['profile', 'issues', 'list', ...]`,** already covered by the area `recommendations` in `AREA_KEYS`.

**D8. The setup facts component moves out of the project page** and is used by both pages.

## Risks / Trade-offs

- [One project can fill the top of the list with five similar issues] → Accepted at first; each entry names its project. Mixing projects is a ranking decision.
- [The interface revamp replaces the page] → The endpoint and its filters stay.
