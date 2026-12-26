## Why

Discovery searches only for what the developer's profile already shows, so someone who wants to
contribute to, say, a "parser" or "home automation" project cannot ask for one. A keyword should
choose the subject while the profile still decides which projects fit (`ideas.md` §19, second idea).

## What Changes

- A signed-in developer can start a **keyword search**. A tracked background job searches GitHub,
  applies the discovery filters, analyzes at most 20 repositories, and ranks them with the same
  scoring as recommendations. Requests never wait for GitHub.
- Results show the match label, technologies and evidence-based reasons, never a score.
- The three questions left open in `ideas.md` are settled:
  - **Cost**: at most 4 search requests and 20 repository analyses per search, one search at a time,
    and 5 minutes between searches (configurable). No search starts while a sync or discovery runs.
  - **No profile overlap**: such repositories are hidden, and the page says how many were left out.
    Showing them would make this a plain GitHub search, which SRS-2 rules out.
  - **Candidate pool**: found repositories do not join it, so recommendations do not change and no
    benchmark run is needed.
- Only the latest search is kept. A new one replaces it.
- A search page at `/app/search`, linked from the dashboard, with progress and results.
- The stored keyword and results are deleted with the GitHub data and listed on the privacy page.

Not included: search history, saving or dismissing a result, adding a result to the
recommendations, a detail page for results, paging beyond the 20 analyzed repositories.

## Capabilities

### New Capabilities

- `keyword-search`: starting a keyword search, how repositories are found, filtered and ranked, its
  limits, its status and results endpoint, and the search page.

### Modified Capabilities

- `sync-jobs`: keyword search is a job type with one active job per user; a second start is refused
  instead of returning the active job, because it may be for another keyword.
- `data-controls`: deletion and the privacy page cover the keyword search and its results.

## Impact

- Backend: new models and API in `recommendations/`, a new `services/keyword_search/`, a job type in
  `jobs/` and `services/jobs.py`, `services/data_deletion.py`, settings, system checks and
  `.env.example`. Shared pieces are moved out of `DiscoveryService` and `load_candidates`, with
  their behaviour unchanged.
- API: `GET` and `POST /api/v1/keyword-search` (additions only).
- Database: two new tables and a new job type choice.
- Frontend: a new route and `features/search/`, the dashboard link, `PrivacyPage.tsx`.
- GitHub: uses the developer's own token and quota.
- No new dependency. Independent of `search-within-recommendations`; ship that one first.
