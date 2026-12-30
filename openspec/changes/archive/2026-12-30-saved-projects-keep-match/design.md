## Context

`RecommendationService.run` loads the candidates, ranks them uncut with `rank_stored` and stores the first `RECOMMENDATIONS_TOP_N` under the job's lock and `lock_developer`. Keyword search ranks repositories outside the pool with `load_repositories` and the same `rank_stored`. Saved projects are refreshed also outside the pool since v0.12.86, so their data is current. The saved list reads stored data only.

## Goals / Non-Goals

**Goals:** a saved entry that never says something untrue about the match, from stored data.

**Non-Goals:** a project page for saved projects outside the recommendations, their issues (idea "Saved projects as a list to work from", module `feedback`), a choice between "not found lately" and "below the first 50".

## Decisions

**D1. Stored at generation, not computed when the page is read.** Ranking in a request would load languages, topics, dependencies and issues for up to 50 entries. The generation has the profile and the configuration loaded and runs when either changes.

**D2. Fields on `SavedRepository`:** `match_label` (blank), `match_reasons` (JSON list of type, text, detail, as `KeywordSearchResult.reasons`) and `matched_at` (null). `matched_at` null means "not known"; `matched_at` with an empty label means "does not match". A table of its own would hold exactly one row per save.

**D3. Extra projects are ranked in a second call of `rank_stored`.** Each project's score is independent of the others, so the result is the same as in one list, and the recommendations cannot gain a project by mistake. `load_repositories` accepts a missing search rank (`None`), as `RepoData` does.

**D4. Written in `_persist` for every saved project of the user,** after `lock_developer` and before the recommendations, which is the lock order of `services/locks.py`. Projects that were ranked get label, reasons and time; projects that were loaded and left out get an empty label and the time; projects that could not be loaded get no time. Recommended ones are written too, so there is no special case; the page prefers the recommendation. Saves made while the job ran are read under the lock; one that was not loaded stays as it is.

**D5. The cause is one value, computed when the list is read:** `not_recommended_reason`, null for a recommended project, else in this order
1. `archived`, `fork`, `inactive`, `no_license`, `not_code` or `unavailable`, from the repository's current ineligibility; other codes give `unknown`;
2. `unknown` when `matched_at` is null;
3. `matches` or `no_match`.

Label and reasons are returned only with `matches`. Reading the rule from the repository keeps it true when the project was archived after the generation.

**D6. Matched issues of extra projects are not locked.** The recommendations rank again when an issue changed meanwhile, because they store the issues. A saved entry stores only a sentence with their number, which the next generation renews.

**D7. Words.** `matches`: "Matches your profile, but is not in your current recommendations." `no_match`: "Does not match your current profile." A rule: "Not recommended because it is archived.", with the phrases the search page uses. `unknown`: "Not in your current recommendations."

## Risks / Trade-offs

- [A saved project outside the pool changes, and no generation becomes due] → Its match is as old as the last generation, at worst until the next refresh. Making every saved project a trigger would start generations that change no recommendation.
- [Many saved projects make a generation slower] → A fixed number of queries, and measured 2026-12-30 on a migrated copy of the local database (40 candidates; 200 saved projects outside the pool with 3,950 issues): median 1.4 s and 34 queries, against 0.4 s and 27 queries without saved projects; peak 17 MB of Python memory.
- [Entries from before the migration] → `unknown` until the next generation.

## Migration Plan

Additive columns with defaults; the reverse drops them. No backfill.
