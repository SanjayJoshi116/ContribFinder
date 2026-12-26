## 1. Extract shared pieces (no behaviour change, D8)

- [x] 1.1 Move the threaded analysis runner out of `DiscoveryService._analyze` into a function taking the user, client factory, repository ids, cancel check and time
- [x] 1.2 Move the developer's login, owned names and discovery input loading out of `DiscoveryService`; expose the qualifying languages from `discovery/queries.py`
- [x] 1.3 Split `load_candidates`: one function builds `RepoData` from a prefetched repository, and a new loader takes repository ids with search ranks (scorable, eligible, not dismissed)
- [x] 1.4 Existing discovery, generation and evaluation tests pass; the committed ranking baseline is unchanged

## 2. Models, job type and settings

- [x] 2.1 `KEYWORD_SEARCH` job type, its steps in `STEPS_BY_JOB_TYPE`, its task in `_task_for`; `jobs` migration
- [x] 2.2 `KeywordSearch` and `KeywordSearchResult` in `recommendations/models.py` (D4) with a unique result per search and repository; migration; `ViewOnlyAdmin`
- [x] 2.3 Settings `KEYWORD_SEARCH_MAX_REPOSITORIES` (20) and `KEYWORD_SEARCH_COOLDOWN_SECONDS` (300), system checks with tests, `.env.example`

## 3. Search service (`services/keyword_search/`)

- [x] 3.1 Pure keyword validation and query planning (D2, D3), with unit tests: allowed and refused characters, word and length limits, `OR`/`NOT`/leading `-` quoted, no languages, a language with a space, one and two bands
- [x] 3.2 Search step: run the queries, prefilter, drop dismissed and known lists, take in turn, cap, store in GitHub ID order, record the choice; `search_refused` when every query is refused
- [x] 3.3 Analysis step with resumable progress; ranking step with `rank_pool`, `explain.reasons` and a fenced write under `job_write` and `lock_developer`
- [x] 3.4 Celery task through `run_tracked_job`, job id only
- [x] 3.5 Service tests with `respx`: full run, cap, fresh repository not fetched again, no overlap counted as left out, resume after a rate limit, cancellation writes nothing, pool and recommendations unchanged, keyword absent from logs

## 4. API

- [x] 4.1 `start_keyword_search` in `services/jobs.py` or the new service: refusals (D6) and the replacing transaction (D5); a concurrent start gives `search_running`, never a 500
- [x] 4.2 `GET` and `POST /api/v1/keyword-search` with serializers, reusing the recommendation ones; dismissed repositories excluded on read
- [x] 4.3 API tests: each refusal and its code, `Retry-After`, CSRF, 401, isolation between users, no score in the response, constant query count, inline mode without Redis
- [x] 4.4 `npm run api:sync`; commit both files

## 5. Data controls

- [x] 5.1 `data_deletion.py`: search results count as repository references, both for the touched ids and for keeping another user's repository; count searches in the audit entry
- [x] 5.2 Privacy page category "Keyword search and its results"; add it to `test_privacy_coverage.py`
- [x] 5.3 Tests: deletion removes the search and its orphan repositories, keeps a repository in another user's results, and stays final while a search runs

## 6. Frontend

- [x] 6.1 `features/search/`: status query under `['jobs', 'keyword-search']` that polls while active, start mutation that cancels an older status fetch first, error texts per code
- [x] 6.2 Search page and result card (reuse `MatchBadge`, `TechnologyChips`, `ExternalLink`, `Loaded`, `Loading`); route `/app/search`; dashboard link
- [x] 6.3 Tests: start, progress, results with the left-out count, no results, each refusal keeps the keyword, failed and stalled job, failed load, returning during a search

## 7. Checks and release

- [x] 7.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format, typecheck, build
- [x] 7.2 One real search against GitHub: record requests, duration and result count in `design.md`, and adjust the defaults if the estimates were wrong
- [x] 7.3 README (feature, settings, quota) and the CLAUDE.md layout
- [x] 7.4 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
