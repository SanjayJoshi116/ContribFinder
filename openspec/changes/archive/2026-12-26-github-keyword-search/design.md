## Context

See proposal.md for motivation. What shapes the approach:

- `rank_pool` is already pure over `RepoData`, but `load_candidates` builds `RepoData` only from
  `RepositoryCandidate` rows.
- Repository analysis (`RepositoryAnalysisService`) works on any stored repository, skips fresh
  data, and is shared between users. The threaded runner around it is a private method of
  `DiscoveryService`.
- Job recovery and Celery tasks carry a job id only, so the keyword must be stored.

Feasibility checks, 2026-12-25:

| Question | Finding |
|---|---|
| Does GitHub combine quoted words with the discovery qualifiers? | Yes. `"parser"` with the 20..999 star band: 3,493 results. |
| Do unaided keywords suit a developer? | Often not. `"machine" "learning"`: 9 of the first 30 have no language, 15 are Jupyter Notebook. |
| Can one request cover several languages? | Yes. `language:Python language:Rust` returned 20 Python and 10 Rust. |
| Does quoting stop qualifier injection? | `"stars:>5"` was searched as text (0 results). |
| How long does analysis take? | The two discovery runs stored locally took 145 s for 40 analyses and 101 s for 21, searches included. For 20, expect one to two minutes. |
| Requests per analysis? | About 15 for a repository never seen (counted from the code, not measured), so about 300 per search. |
| One real search (2026-12-26)? | 51 s: 4 search requests, 120 results, 20 repositories analyzed, 20 results stored. Analysis requests are not recorded, so the 300 stays an estimate. Defaults kept. |

## Goals / Non-Goals

**Goals:** reuse filtering, analysis, scoring and explanation unchanged; keep recommendations and
the candidate pool untouched; stay inside one user's GitHub quota.

**Non-Goals:** a general search engine; changing `ScoringConfig`; feedback on search results.

## Decisions

**D1. Results do not enter the candidate pool.** Pool membership changes later recommendations,
which would make this a ranking change. The job writes shared `Repository` data and its own result
rows, never `RepositoryCandidate`. If a found repository is already in a pool, its refreshed data
can trigger the normal freshness regeneration, exactly as a background refresh does.

**D2. Two queries per star band.** One pairs the keyword with the developer's strongest languages
(up to 3, in one request), the other is the keyword alone. With the two default bands that is 4
requests. Without a qualifying language only the plain query runs. Results are taken in turn from
the queries, language ones first, de-duplicated, until 20 pass the filters. *Alternative:* the
keyword alone; rejected because most of the analysis budget would go to repositories the relevance
gate then hides.

**D3. Strict keyword input.** 2 to 100 characters, at most 5 words of letters, digits and `. + # - _`,
each with a letter or digit. Anything else is a 400. Each word is sent in double quotes, so
operators (`OR`, `NOT`, a leading `-`) and qualifiers stay plain text. The keyword is user data: it
is never logged.

**D4. Storage: one `KeywordSearch` per developer plus `KeywordSearchResult`, in `recommendations/`.**
`KeywordSearch` is one-to-one with `DeveloperProfile` and holds the keyword, its job and the
analyzed, left-out and unchecked counts. A result holds the repository, position, match label, technologies,
activity label, relevant issue count and reasons. Reasons are JSON, not `RecommendationReason` rows:
they come from the same `explain.reasons`, are only displayed, and disappear with the next search.
Cascading from the profile gives deletion for free. *Alternative:* results in
`SyncJob.metadata`; rejected because that is internal, and repositories would have no foreign key.

**D5. Starting replaces the previous search.** In one transaction: create the job, lock the
developer (`services/locks.py` order), point `KeywordSearch` at the new job and keyword, delete the
old results. So the shown results always belong to the shown keyword. The cost is that a failed
search leaves no earlier results.

**D6. Limits.** The partial unique constraint gives one active search. A start is refused with:
`search_running` (409), `discovery_running` (409, while a sync, analysis or discovery is active: they
share the 30 searches per minute, and parallel requests trip secondary limits), `github_not_connected`
(409), `not_analyzed` (409, no profile) or `search_cooldown` (429 with `Retry-After`). The cooldown
runs from the previous start whatever its outcome, because a failed search used quota too. It outlives
the search itself but not a deletion of the GitHub data, which removes the job. At 300 s, 12 searches
an hour use about 3,600 of 5,000 requests in the worst case. A sync started during a search is
allowed: rate limits already end in a retry.

**D7. Steps `search` → `analysis` → `ranking`, resumable.** The search step stores the chosen
repository ids and search ranks in the job metadata at its end; a retry inside it repeats at most 4
requests. The analysis step records finished ids, as discovery does. The ranking step loads the
developer and the repositories, drops dismissed and ineligible ones, calls `rank_pool` with the active
configuration and minimum score, and writes under `job_write` and `lock_developer`.

**D8. Extract, do not copy.** Three behaviour-preserving moves: the threaded analysis runner and the
developer inputs (login, owned names, qualifying languages) out of `DiscoveryService`, and the
`RepoData` construction out of `load_candidates`. Existing tests must pass unedited, apart from
import or patch paths.

**D9. One endpoint for status and results.** `GET /api/v1/keyword-search` returns the job, keyword,
counts and results together. The list is not paginated because it never exceeds the analysis cap.
Dismissed repositories are excluded when reading, so a later dismissal applies. The SPA polls it
under `['jobs', 'keyword-search']`, which delete-data already clears.

## Risks / Trade-offs

- [Few or no results for a narrow keyword or thin profile] → the page says how many projects were
  analyzed and left out; the language query (D2) improves the odds.
- [GitHub's repeated `language:` behaviour is observed, not a documented guarantee] → if it changes,
  the plain query still works; the tests pin the text we send.
- [Quota shared with discovery] → D6; limits are settings.
- [Repositories from replaced searches stay stored without any reference] → public shared data, and
  the same already happens to evicted candidates. They are not refreshed. Cleanup is out of scope.
- [Results age] → the page shows when the search ran.

## Migration Plan

Additive, reversible migrations: `jobs` (choice) and `recommendations` (two tables). Rolling back
the code needs no data change beyond reversing them; pending search jobs should finish first.
