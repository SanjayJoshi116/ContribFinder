## Context

Since `saved-projects-keep-match` each generation ranks the saved projects outside the pool too, and `_store_saved` keeps label and reasons. The issues it matched are at hand there and are thrown away. Since `act-on-search-results` a search result stores `issue_ids`, and the view resolves them with one query. The app's issue page serves only issues of recommendations.

## Goals / Non-Goals

**Goals:** from the saved page to an issue in one or two clicks.

**Non-Goals:** an issue page for projects that are not recommended, recording a click on such an issue (its event would belong to no recommendation), sorting or filtering the saved list.

## Decisions

**D1. `SavedRepository.issue_ids` (JSON list, best first),** written in `_store_saved` together with label and reasons, and copied from the result in `save_result`. The same form as `KeywordSearchResult.issue_ids`, for the same reason: a closed issue is deleted and disappears from the list by itself.

**D2. `match.issues` in the saved list,** in the form of a search result's issues, only with the cause `matches`, like the label. The view collects the ids of the page and loads them with one query.

**D3. A recommended entry gets `recommendation.relevant_issue_count`** and links to `/app/recommendations/{id}#relevant-issues`, as the card does. The project page shows the issues with their notes, so they are not listed twice.

**D4. The list on the search page moves into a shared component** used by both pages, closed by default.

**D5. The reason about issues is not repeated:** the saved entry shows only the first reason today, which is rarely that one. No rule for it.

## Risks / Trade-offs

- [The list is as old as the last generation] → Closed issues disappear at once; new ones appear with the next generation. The same holds for the label.
- [An issue was assigned or labeled as blocked since] → Shown until the next generation, as for recommendations.

## Migration Plan

One additive column with an empty default; the reverse drops it. Entries from before show no issues until the next generation.
