## Why

A developer with up to 50 recommendations can narrow them by language, framework or activity, but
cannot look for a word such as "parser" or a project name they remember. The stored data already
answers that without a GitHub call (`ideas.md` §19, first idea).

## What Changes

- `GET /api/v1/recommendations` accepts `q`: every word must appear (case-insensitive) in the
  repository's full name, description or one of its topics. It combines with the other filters.
- The dashboard's filter form gets a search box, kept in the URL as `q` like the other filters and
  cleared by "Clear filters". It appears under the same rule as the filters (more than 20
  recommendations, or a filter already active).
- Order, match labels and reasons do not change: `q` only hides rows, so this is not a ranking
  change and needs no benchmark run.

Feasibility: at most `RECOMMENDATIONS_TOP_N` (default 50) rows per developer are searched, so plain
substring matching needs no index, extension or migration.

Limit, on purpose: it searches stored recommendations only. A keyword discovery never found gives
no result; that is the separate change `github-keyword-search`.

Not included: relevance ranking of the text match, typo tolerance, README or issue text, highlighting.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendations-view`: the list gains the `q` filter, and the dashboard gains the search box.

## Impact

- Backend: `RecommendationFilter` in `recommendations/api.py`. No migration, no GitHub request.
- API: one optional query parameter (not breaking); OpenAPI schema and generated types.
- Frontend: `features/recommendations` (`api.ts`, `RecommendationList.tsx`).
