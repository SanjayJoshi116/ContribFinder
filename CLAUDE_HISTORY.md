# CLAUDE_HISTORY.md

Release-by-release record moved out of `CLAUDE.md` §7: phase FRs, deviations as built,
carry-overs and every fix release. Durable rules are summarized in `CLAUDE.md` §7 "Rules learned
in past releases"; this file is the detail. Append new release entries at the end.

## 7. Implementation roadmap (function by function)

Build in phase order. Each FR is one unit of work. A phase is done only when every FR in it
meets its **Done when** and its tests pass. Create one OpenSpec change per phase before
starting it.

### Phase 1 — Foundation  → *User can sign in with GitHub*  ✅ shipped in v0.1.0

Archived: `openspec/changes/archive/2026-09-28-phase-1-foundation/`. Specs: `api-platform`,
`github-authentication`.

Scaffolding: monorepo, docker-compose (backend, worker, beat, postgres, redis, frontend),
split settings via django-environ, Celery app, DRF plus drf-spectacular, Vite React TS app,
CI (ruff, mypy, pytest, eslint, prettier, tsc, vitest, build).

**FR-AUTH-001: GitHub authentication**
- Where: `accounts/`, `github/models.py`
- Build: `GET /api/v1/auth/github` (redirect with a `state` param), `GET /api/v1/auth/github/callback`
  (verify state, exchange code, upsert `User` and `GitHubAccount(github_id, username, avatar_url,
  encrypted access_token)`), frontend "Continue with GitHub" landing page.
- Done when: login creates a session; the token is stored encrypted and absent from every response and log.

**FR-AUTH-002: Authenticated session**
- Build: `GET /api/v1/auth/me`, `POST /api/v1/auth/logout`, session expiry, CSRF endpoint.
  Frontend auth guard using TanStack Query on `/auth/me`.
- Done when: protected routes redirect when logged out; logout invalidates the session.

**FR-AUTH-003: Disconnect GitHub** (the endpoint lands here; data deletion in FR-DATA-003)
- Build: `POST /api/v1/auth/github/disconnect` → revoke the token through the GitHub API, then delete `GitHubAccount`.
- Done when: after disconnect the token no longer works and no copy of it remains.

### Phase 2 — GitHub data ingestion  → *User's GitHub data is in ContribFinder*  ✅ shipped in v0.2.0

Archived: `openspec/changes/archive/2026-09-28-phase-2-github-ingestion/`. Specs: `github-data-sync`, `sync-jobs`. The local real-worker
carry-over from Phase 1 is closed; Docker verification moves to Phase 3.

**Carry-over from phase-1-foundation:** the local Celery worker against real Redis (WSL) is
verified. `docker compose up` verification is still open (no Docker on the dev machine).

**SyncJob model**: `job_type, status (PENDING|RUNNING|COMPLETED|FAILED|RETRYING|CANCELLED),
user, started_at, completed_at, attempts, error, metadata`.

**FR-GH-001: Profile information**
- Build: `GitHubClient.get_authenticated_user()`; task `sync_github_profile`; store username,
  name, bio, company, location, blog, followers, following, public_repos, created_at.

**FR-GH-002: Public repositories**
- Build: `GitHubClient.get_repositories(username)`; task `sync_user_repositories`; persist the user's
  own repositories (owned, non-fork flag kept) with the metadata from SRS-2 §10.

**FR-GH-003: Repository languages**
- Build: `GitHubClient.get_languages(owner, repo)` → `RepositoryLanguage(repo, language, bytes)`.

**FR-GH-004: Repository topics**
- Build: topics from the repo payload → `RepositoryTopic`.

**FR-GH-005: Profile README**
- Build: `GitHubClient.get_readme(owner, repo)` (raw); look up `{username}/{username}`.
  Store the raw README separately from anything derived from it.
- Done when: users without a profile README still complete sync (`has_profile_readme=False`).

**FR-GH-006: Pagination**
- Build: a generic `_paginate()` in GitHubClient that follows `Link` headers, with a per-call page cap.

**FR-GH-007: Rate limits and transient failures**
- Build: timeouts, exponential backoff, `Retry-After` / `X-RateLimit-Reset` handling that
  schedules a Celery retry (never a hot loop), ETag conditional requests, Redis cache.
- Done when: fixture tests cover 403/429 secondary limits, 5xx retry, and 304 not-modified.

**FR-DATA-001: Sync status**
- Build: `POST /api/v1/profile/sync` (enqueue, return job id), `GET /api/v1/sync/status`;
  onboarding screen polls the status and shows per-step ticks (Profile, README, Repos, Languages, Topics).
- Done when: the browser never blocks on a sync request; last-synced time is shown.

### Phase 3 — Developer profile (deterministic)  → *User sees a structured technical profile*  ✅ shipped in v0.3.0

Archived: `openspec/changes/archive/2026-09-29-phase-3-developer-profile/`. Specs:
`skill-detection`, `interest-detection`, `developer-profile` (plus deltas to `github-data-sync`
and `sync-jobs`). Docker verification is carried over to Phase 4.

Deviations from the sketch below, as built:
- `DeveloperProfile` has **no** `profile_readme_raw`: the raw README stays on `GitHubProfile`
  (raw data in one place). The profile also stores `languages`, `experience_signals` and
  `analysis_config` (weights, thresholds, `TAXONOMY_VERSION`).
- Analysis is the final `analysis` step of the GitHub sync (after new `dependencies` and
  `contributions` steps) and a standalone `profile_analysis` job (task
  `developers.extract_developer_skills`). Failures use `analysis_failed` and are not retried.
- Contribution evidence comes from merged PRs (search API) and recent public pushes (events
  API); contributed repos are stored and linked as `UserRepository(relation=contributor)`.
- Manifests also include `pom.xml` and `build.gradle(.kts)` (SRS-2 §13 lists Java build files).
- The summary names languages by skill confidence, not bytes, and ignores README-only skills.

**FR-PROFILE-001: Structured profile**
- Build: `DeveloperProfile(user, summary, experience_level, preferred_project_size,
  preferred_issue_difficulty, profile_readme_raw, analyzed_at)`; `GET /api/v1/profile`.

**FR-PROFILE-002: Identify skills**
- Build: `services/profiling/taxonomy.py`, a canonical skill catalog with aliases and categories
  (language, framework, database, cloud, devops, tool) and dependency-name mappings.
  Evidence collectors:
  - `readme_skills(readme)`: section and keyword extraction against the taxonomy
  - `language_skills(repo_languages)`
  - `topic_skills(repo_topics)`
  - `dependency_skills(manifests)`: requirements.txt, pyproject.toml, package.json, go.mod, Cargo.toml
  - `contribution_skills(events)`: commits and PRs to other repos, where available
- Task: `extract_developer_skills`.

**FR-PROFILE-003: Identify interests**
- Build: `interest_extractor` that maps README phrases, repo descriptions and topics to an interest
  taxonomy (AI, developer tooling, web, databases, infra, security, data eng, mobile…) using synonyms.
  `GET /api/v1/profile/interests`.

**FR-PROFILE-004: Evidence per skill**
- Build: `SkillEvidence(developer_skill, source, supporting_repo?, detail, observed_at)`.
  `GET /api/v1/profile/skills` returns skills with their evidence.
- Done when: the UI shows *why* each skill was detected ("8 repositories, dependency usage, README").

**FR-PROFILE-005: Configurable confidence**
- Build: `EVIDENCE_WEIGHTS` in settings (defaults from SRS-1 §15: README 0.20, topic 0.30,
  language 0.50, dependency 0.60, commit 0.80, PR 0.90, repeated contribution 1.00);
  `compute_confidence(evidence) → 0..1`, with diminishing returns so a single README mention stays low.
  Experience level (beginner/intermediate/experienced) comes from several signals and is used
  only for matching.

Frontend: profile page with skill bars labeled by evidence (not "expertise %"), languages chart,
interests, and a refresh button.

### Phase 4 — Repository discovery  → *System builds a candidate pool*  ✅ shipped in v0.4.0

Archived: `openspec/changes/archive/2026-09-29-phase-4-repository-discovery/`. Specs:
`repository-discovery`, `repository-analysis`, `repository-activity` (plus a delta to
`sync-jobs`). Docker verification and the Windows Ctrl+C issue are carried over to Phase 5.

Deviations from the sketch below, as built:
- Provenance is split: one `RepositoryCandidate` per (developer profile, repository) plus
  `CandidateDiscovery` rows (source, query, search rank, first/last seen), so a repository found
  by several queries is one candidate with several sources. Candidates FK `DeveloperProfile` and
  cascade with it.
- The discovery job is `repository_discovery` (task `repositories.generate_candidates`) with
  steps queries → search → interactions → analysis → pool. It starts after every completed sync
  or profile analysis. Analysis is shared across users (`services/repositories/`) and runs
  `DISCOVERY_ANALYSIS_CONCURRENCY` threads; the backlog uses the app's client credentials.
- Eligibility (`is_eligible`, `ineligible_reason`) is stored separately from the lifecycle.
- The pool cap keeps the best candidates in analysis order (interacted, best search rank);
  locally `.env` sets `DISCOVERY_MAX_POOL` and `DISCOVERY_MAX_ANALYSES_PER_RUN` (10 for fast
  runs, 40 for benchmark exports).
- Since `discovery-size-mix`: each query runs once per star band (`DISCOVERY_STAR_BANDS`, the
  budget counts requests; ranks restart per band, so the cap keeps a size mix; job metadata
  `pool_bands`), and lists/docs repositories are rejected or made ineligible as `not_code`.
- Added beyond the FRs: dead-worker recovery (`SyncJob.heartbeat`, `jobs.recover_stale_jobs`,
  `SYNC_STALE_AFTER_SECONDS` 10 min), `REDIS_SOCKET_TIMEOUT`, and a threaded local worker.

**FR-REPO-001: Generate candidates**
- Build: `services/discovery/queries.py` turns top skills and interests into GitHub search queries
  (`language:python topic:django`, `topic:developer-tools language:python`, …), with a budget of
  N queries per run. `GitHubClient.search_repositories(q)`. Task `generate_candidates`.
  Hard filters: not archived, not a fork, pushed within X days, has a license, excludes the user's own repos.

**FR-REPO-002: Record discovery source**
- Build: `RepositoryCandidate(developer, repository, source ∈ {language_search, topic_search,
  skill_search, interest_search, similar_repo, previously_interacted}, query, discovered_at)`.

**FR-REPO-003: Analyze repository metadata**
- Build: tasks `sync_repository`, `sync_repository_readme`; also fetch the CONTRIBUTING, CODE_OF_CONDUCT
  and issue-template presence. Repo lifecycle field:
  `DISCOVERED → FETCHING → ANALYZED → INDEXED → RECOMMENDABLE`, `→ STALE → REFRESHING`, plus `FAILED`.
  (`EMBEDDED` comes in Phase 6.)

**FR-REPO-004: Activity signals**
- Build: `services/matching/activity.py` computes days since the last push, recent commits and PRs,
  contributor count, release recency and open-issue count → `RepositorySnapshot` plus a label
  (`recently_active | moderately_active | low_activity`).
- Periodic Celery beat job marks repos STALE by data type (metadata: hours, README: longer).

### Phase 5 — Recommendation engine (deterministic)  → *Personalized repo recommendations*  ✅ shipped in v0.5.0

Archived: `openspec/changes/archive/2026-09-29-phase-5-recommendation-engine/`. Specs:
`recommendation-engine`, `recommendation-explanations`, `recommendations-view` (plus a delta to
`sync-jobs`). The Windows Ctrl+C issue is carried over to Phase 8a; Docker Compose verification
moved to future scope.

Deviations from the sketch below, as built:
- Signal keys are `skill`, `language`, `interest`, `framework`, `activity`, `openness`; per-signal
  values live in `Recommendation.signal_scores` (JSON), not one column per signal.
- `ScoringConfig` also stores `params` (bands, activity values, openness points, technology
  source weights) and `description`; a partial unique constraint keeps one config active.
- Relevance gate: a candidate needs a skill, language, framework or interest match above 0;
  activity and openness alone never make a recommendation (found while implementing).
- Recommendations are upserted per (developer, repository), so ids survive regenerations; no
  history is kept. `technologies`, `activity_label` (blank when unknown) and `size` (contributor
  thresholds) are stored on the row for filters.
- Reason types are `skill, language, framework, interest, activity, openness`; `domain`,
  `difficulty` and `issue_availability` wait for Phases 6–7.
- There is no separate `refresh_recommendations` trigger per change: the beat task sweeps every
  30 minutes. The API exposes no score or rank. Filters show only past one page (20) or when
  active. Save lives in Phase 8a.

**FR-REC-001: Calculate relevance**
- Build: signal calculators in `services/matching/`, each returning `(score 0..1, evidence[])`:
  `skill_match`, `language_match`, `framework_match`, `interest_match` (taxonomy overlap),
  `activity_signal`, `contribution_openness` (CONTRIBUTING present, good-first-issue label exists).

**FR-REC-004: Configurable weights**
- Build: `ScoringConfig(version, weights JSON, is_active, created_at)`. Seed `v1-deterministic`
  (experimental): skill 0.40, language 0.20, interest 0.15, framework 0.10, activity 0.10,
  openness 0.05.

**FR-REC-002: Rank candidates**
- Build: `services/ranking/score.py` computes a weighted sum → `Recommendation(developer, repository,
  score, per-signal scores, scoring_config, generated_at)`. Keep the top N (≥ 20).
  Tasks `generate_recommendations`, `refresh_recommendations` (run on profile change or repo change).

**FR-REC-005: Record the scoring config**
- Done when: every Recommendation has a non-null FK to the ScoringConfig that produced it.

**FR-REC-003: Explanations**
- Build: `services/ranking/explain.py` turns signal evidence into
  `RecommendationReason(recommendation, type ∈ {skill, language, framework, interest, domain,
  activity, difficulty, issue_availability}, text, weight)`. Only reasons backed by a
  non-zero signal are created. Match label comes from score bands (Strong/Good/Partial).

**FR-REC-006: Filtering**
- Build: `GET /api/v1/recommendations?language=&framework=&activity=&size=&page=` (django-filter);
  `GET /api/v1/recommendations/{id}`. Difficulty and contribution-type filters are added in Phase 7.

Frontend: dashboard (profile summary, recommendation cards with name, owner, description,
technologies, match label, reasons, activity, save, GitHub link), filters, repository detail page
(overview, why it matches, technologies, topics, activity, contribution guidelines, README excerpt,
GitHub link).

### Phase 8a — Feedback and data controls (MVP)  ✅ shipped in v0.6.0

Archived: `openspec/changes/archive/2026-10-01-phase-8a-feedback-data-controls/`. Specs:
`recommendation-feedback`, `data-controls` (plus a delta to `github-authentication`). The Ctrl+C
carry-over is closed (§6 Known issues). No carry-overs; Docker Compose verification stays future
scope. **The MVP definition of done is met.**

Deviations from the sketch below, as built:
- Save and dismiss state live in their own tables in the new `feedback` app
  (`SavedRepository`, `DismissedRepository`), not in `recommendations/`. The event log is
  append-only history; it is not used to derive current state.
- Feedback actions also include `unsaved` and `undismissed`. Each event snapshots
  `repository_full_name`, `match_label`, `rank` and `config_version`; repository and
  recommendation FKs are `SET_NULL`, so events survive regenerations and deletions. `viewed` is
  de-duplicated within `FEEDBACK_VIEW_DEDUP_MINUTES` (30).
- Dismiss deletes the recommendation row and any save; `RecommendationService._persist` re-checks
  dismissals inside its transaction. Restore (`DELETE /dismissed/{repository_id}`) starts a
  generation, which brings the project back.
- One deletion routine (`services/data_deletion.py`) serves delete-data, disconnect and account
  deletion. It also removes orphaned shared repositories and purges the user's GitHub response
  cache (`github:etag:{pk}:*`, `github:ratelimit:{pk}`). Disconnect deleting data is a behavior
  change. Audit entries lose their user link (`SET_NULL`) when the account is deleted.
- FR-DATA-002 needed no backend change: the dashboard shows the running stage
  (`usePipelineStage`) next to Refresh.
- Frontend pitfalls found in manual testing: a mutation started from a component that the
  optimistic update unmounts must use `mutateAsync` (per-call `mutate` callbacks are skipped after
  unmount); a short generation can finish between two status polls, so the list refreshes on any
  newly seen finished job.

**FR-FEEDBACK-001: Record views** · **FR-FEEDBACK-004: Repo/issue interactions**
- Build: `RecommendationFeedback(user, recommendation, action ∈ {viewed, saved, dismissed,
  opened_repository, opened_issue}, created_at)`; `POST /api/v1/recommendations/{id}/feedback`.
  Stored independently from the recommendation; used for analytics only (no ranking changes yet).

**FR-FEEDBACK-002: Save** · **FR-FEEDBACK-003: Dismiss**
- Build: `SavedRepository(user, repository, saved_at)`; saved list page; dismissed repos are
  excluded from later ranking runs.

**FR-DATA-002: Refresh profile**: the refresh button triggers the Phase 2→5 pipeline with SyncJob tracking.

**FR-DATA-003: Delete data**
- Build: `DELETE /api/v1/profile/github-data`, `DELETE /api/v1/auth/account`; disconnect flow
  = revoke token → delete GitHub-derived data → keep only account essentials. Privacy page
  lists what is stored. Audit-log these actions.

### MVP definition of done (SRS-2 §82)  ✅ met in v0.6.0

Sign in with GitHub · public profile analyzed · profile README analyzed when present ·
see skills with evidence, interests, and languages · ≥ 10 repository recommendations with
reasons · open on GitHub · filter · save · refresh · see last-synced time · disconnect/delete data.

### MVP+ / future

**Phase 6 — Semantic matching** (future; AI provider not chosen)
- `services/ai/` interfaces: `EmbeddingProvider.embed(texts)`, `LLMProvider.extract(schema, text)`
  with Pydantic validation. Embedding dimension comes from settings.
- Developer, repository and issue embeddings (pgvector), `semantic_match` signal, `EMBEDDED` lifecycle
  state, a new ScoringConfig version that includes semantic weight. Tasks `generate_*_embedding(s)`.
- AI failures fall back to deterministic scoring.

**Phase 7 — Issues** (MVP+)  ✅ shipped in v0.7.0

Archived: `openspec/changes/archive/2026-10-13-phase-7-issues/`. Specs: `issue-ingestion`,
`issue-analysis`, `issue-matching` (plus deltas to `repository-analysis`, `recommendation-engine`,
`recommendation-explanations`, `recommendations-view`, `recommendation-feedback`). No carry-overs;
Docker Compose verification stays future scope.

Deviations from the sketch below, as built:
- The client method is `list_open_issues` (one page of 100 most recently updated, PRs dropped,
  410 = none). Issues are an analysis part (`REPO_STALE_AFTER["issues"]`, 6 h); the backlog
  queues `repositories.sync_repository_issues` when only issues are stale. No separate
  `github:issues:*` cache key: the ETag cache covers it.
- Analysis lives on the `Issue` row (canonical labels, type, difficulty, technologies, evidence)
  and is recomputed on every fetch. Difficulty is a vote: a level needs 2 agreeing signals and
  no contradiction. Two or more technologies vote intermediate (otherwise intermediate could
  never win); an empty body or no technology abstains. HTML/CSS are not issue technologies, and
  `bug` is a title keyword for `[Bug]:` prefixes (both found in manual testing).
- Issue matching runs inside generation for candidates past the relevance gate (one query) and
  feeds the `issue_fit` and `difficulty_fit` signals. All numbers, including approachability
  values, are `params.issues` of the new active config `v2-deterministic`. Stored configs are
  validated with `stored=True`, so v1 (no issue signals) still scores, with issue weights 0.
- `Recommendation` stores `relevant_issue_count`, `issue_difficulties` and
  `issue_contribution_types` snapshots for the filters. `RecommendedIssue.reasons` is JSON, not
  `RecommendationReason` rows. Persist locks the matched issues and drops any deleted meanwhile.
- `issues.Difficulty` is `developers.IssueDifficulty` (one OpenAPI `DifficultyEnum`).
- `opened_issue` feedback requires `issue_id` of one of the recommendation's relevant issues and
  stores `issue` (`SET_NULL`) plus `issue_number`.

Sketch:
- FR-ISSUE-001: `GitHubClient.get_issues`, task `sync_repository_issues`, `Issue` model.
- FR-ISSUE-002: label normalization (good first issue, help wanted, docs, bug, enhancement, …).
- FR-ISSUE-003: contribution type (label and keyword rules first).
- FR-ISSUE-004: difficulty ∈ {beginner, intermediate, advanced, unknown}; default `unknown`.
- FR-ISSUE-005: issue match signals, reasons, and an issue detail page that separates GitHub-provided
  data from ContribFinder analysis; add difficulty and contribution-type filters.

**Phase 8b — Evaluation** (MVP+)  ✅ shipped in v0.8.0

Archived: `openspec/changes/archive/2026-10-14-phase-8b-evaluation/`. Spec:
`recommendation-evaluation`. No carry-overs; Docker Compose verification stays future scope.

Deviations from the sketch below, as built:
- Evaluation is offline (management commands, no API, model or UI) and ranks through
  `services/ranking/pipeline.rank_pool`, which generation now calls too, so the two cannot drift.
- The seed benchmark `benchmark-v1` is six persona developers over 40 fictional `bench/`
  repositories, judged from the persona descriptions before any run; real developers can be
  added with `export_benchmark_developer` (anonymized, unjudged) and judged by hand.
- Improvement rule: NDCG@10 strictly higher and no other metric lower by more than 0.01.
  `baselines.json` pins min score 0.10 and top N 50 so a local `.env` cannot change CI's numbers.
- Result on `benchmark-v1`: v2 is **not** an improvement over v1 (NDCG@10 +0.0195, P@5 −0.0333).
  v2 stays active; tuning is left to a later change, which must win on the benchmark.

Sketch:
- Fixed benchmark developers with hand-labeled relevant repos; compute Precision@5/10,
  Recall@10, MRR and NDCG per ScoringConfig. A ranking change counts as an improvement only if it wins here.

**Ranking experiment — v3 candidates** (MVP+)  ✅ shipped in v0.9.0 (no ranking change)

Archived: `openspec/changes/archive/2026-10-14-ranking-v3-deterministic/` (results in
`candidates/RESULTS.md`). Specs: deltas to `recommendation-engine` and `recommendation-evaluation`.
- Added `holdout-v1` (acceptance only) and the replacement rule; optional parameters
  `issues.difficulty_fit_mode` (`best`/`weighted`) and `relevance_scaling`, off in v1/v2.
- 15 predeclared candidates; none beat both v1 and v2 on `benchmark-v1`, so no v3 was seeded and v2
  stays active. Relevance scaling fixed the off-topic top-5 problem but pushed weak relevant
  repositories under the global `RECOMMENDATION_MIN_SCORE`.
- Carry-over: closed by the next experiment below (its diagnosis also corrects this one's).

**Ranking experiment — configuration minimum score** (MVP+)  ✅ shipped in v0.10.0 (no ranking change)

Archived: `openspec/changes/archive/2026-10-14-ranking-min-score-config/` (results in
`candidates/RESULTS.md`). Specs: deltas to `recommendation-engine` and `recommendation-evaluation`.
- Added `params.min_score` / `min_score_basis` (`score` | `relevance`; absent = setting),
  `evaluate_ranking --min-score` as override, `baselines.json` format 2, fresh `holdout-v2` and the
  rule that a seen holdout cannot accept a later search (next search adds `holdout-v3`).
- 16 candidates; none qualified on `benchmark-v1` and each matched its v3 base exactly: the minimum
  score was never the constraint. The repositories relevance scaling drops for dev-beginner have a
  relevance part near 0.008 and are judged 1; both holdouts favor the candidates.
- Carry-over: closed in part by the change below (tooling shipped; judging carried over).

**Benchmark tooling — real developers** (MVP+)  ✅ shipped in v0.11.0 (no ranking change)

Archived: `openspec/changes/archive/2026-10-14-benchmark-real-judgments/`. Spec: delta to
`recommendation-evaluation`.
- Developer `kind` (`persona` | `real`) with persona/real means in reports; `benchmark_sheet`
  (blind CSV), `import_judgments`, `build_benchmark`; `selection_dataset()` picks `benchmark-v2`
  once it holds a judged real developer, else `benchmark-v1`; `baselines.json` format 3 (by dataset).
- Exports and sheets live in the gitignored repo-root `judging/` (`../../judging/...` from
  `apps/backend`, where `npm run manage` runs); commands create output folders.
- Carry-over 1 (discovery bias): closed by `discovery-size-mix` below.
- Carry-over 2: re-export `real-a`, judge every row, import, build `benchmark-v2`, evaluate
  v1/v2 (all/persona/real) and `--write-baseline` for it, before any further ranking search.
  Still open after v0.12.0 (the re-export is done, see below).

**Discovery project-size mix** (MVP+)  ✅ shipped in v0.12.0 (no ranking change)

Archived: `openspec/changes/archive/2026-10-15-discovery-size-mix/`. Spec: delta to
`repository-discovery`.
- Star bands per query (`DISCOVERY_STAR_BANDS`, default `20..999` and `1000+`, validated by a
  system check); `DISCOVERY_MAX_QUERIES` counts requests (default 20); job metadata `pool_bands`.
- `not_code` rejects or makes ineligible lists and docs repositories (`awesome-*` names,
  `DISCOVERY_EXCLUDED_TOPICS`, no primary language); the pool step re-checks stored data
  (`pool_not_code`), since fresh analyses skip eligibility.
- Re-export `judging/real-a-v2.json` (40 candidates): median contributors 906 → 56.5, under 50
  2/39 → 19/40. Docs-style repositories with a code language (`system-design-primer`) still pass.
- Carry-over: judge `real-a-v2` (benchmark-tooling carry-over 2 above) before any ranking search.

**Security hardening** (MVP+, fix release)  ✅ shipped in v0.12.1 (no ranking change)

Archived: `openspec/changes/archive/2026-10-19-security-hardening/`. Specs: deltas to
`api-platform`, `github-authentication`. Batch 1 of `Bug_Backlog.md` (repo root: the verified
codebase sweep of 2026-10-19, 147 findings in 11 fix batches).
- `NUM_PROXIES` (default 0; `.env.example` 1 for the Vite proxy) is the only trust switch for
  forwarded headers: DRF throttles, `services.audit.client_ip` (DRF's `get_ident`, so audit and
  throttling share one rule) and `SECURE_PROXY_SSL_HEADER`.
  Check `core.W002` warns on SSL redirect with no trusted proxy.
- `core.startup.run_startup_checks()` runs from `wsgi.py` and Celery `worker_init`/`beat_init` when
  `RUN_STARTUP_CHECKS` (production only). `config/celery.py` now defaults to production settings;
  the npm runners set development (`loadEnv()` in `scripts/env.mjs`), the image sets production.
- OAuth states: session key `github_oauth_states` (`{state: issued_at}`),
  `OAUTH_STATE_MAX_PENDING` 5, `OAUTH_STATE_TTL_SECONDS` 600.
- Carry-over: closed by batch 2 below (E-3); batch 3 (evaluation tooling) still precedes judging.

**Privacy and deletion finality** (MVP+, fix release)  ✅ shipped in v0.12.2 (no ranking change)

Archived: `openspec/changes/archive/2026-10-19-privacy-deletion-finality/`. Specs: deltas to
`data-controls`, `github-authentication`, `recommendation-evaluation`. Batch 2 of `Bug_Backlog.md`.
- `services/job_guard.py`: `job_write(job_id)` (transaction + `SELECT … FOR UPDATE` on the job,
  `JobCancelled` unless RUNNING) wraps every job write of user data; `save_progress(job, **fields)`
  stores steps/metadata only while RUNNING. Deletion cancels jobs first, so it waits for an
  in-flight write and later writes see the cancel. `JobCancelled` lives in `services/errors.py`.
  New job services must use both, and fetch before entering `job_write` (never I/O under the lock).
- `ProfileAnalysisService(user, job_id=...)`; without a job id it writes unguarded (tests only).
- Disconnect rotates the unusable password (ends every session); delete-data clears
  `display_name`; account deletion runs `audit.anonymize_user_entries`.
- Re-sign-in with a new token queues `github.revoke_replaced_token` (encrypted old token only,
  single-token revoke via `oauth.revoke_token`); the task re-checks the stored token.
- `export_benchmark_developer` drops interacted repositories unless `--include-interacted`.
- Carry-over: closed by batch 3 below.

**Evaluation tooling integrity** (MVP+, fix release)  ✅ shipped in v0.12.3 (no ranking change)

Archived: `openspec/changes/archive/2026-10-19-evaluation-tooling-integrity/`. Spec: delta to
`recommendation-evaluation`. Batch 3 of `Bug_Backlog.md`.
- `baselines.json` format 4 (`top_n` per dataset; `baseline.top_n(data, dataset)` reads 1–4).
  `baseline.write` merges per config and raises `BaselineError` before writing when a different
  top N leaves a recorded config out. `baseline.default_datasets()` is what `--write-baseline`
  rewrites without `--dataset`: `benchmark-v1`, recorded datasets with files, and `benchmark-v2`
  once it is the selection benchmark. `--min-score` with `--write-baseline` is refused.
- `read_sheet` skips `#` lines only above the header and parses the rest as one CSV stream;
  all-blank rows are ignored, repeated repositories and grades without a repository fail naming
  the CSV line. `import_sheet` sets `sheet.JUDGED` as developer and export description.
- `build` rejects inputs that are not `dict` with `format == FORMAT`.
- Write the first `benchmark-v2` baseline without `--config`: a new dataset entry holds only the
  configs evaluated, and the baseline test requires v1 and v2.
- Carry-over: judge `real-a-v2` (K-1), build `benchmark-v2`, evaluate v1/v2 and write its
  baseline, before any further ranking search.

**Job lifecycle and claim fencing** (MVP+, fix release)  ✅ shipped in v0.12.4 (no ranking change)

Archived: `openspec/changes/archive/2026-10-19-job-claim-fencing/`. Specs: deltas to `sync-jobs`,
`repository-analysis`, `developer-profile`. Batch 4 of `Bug_Backlog.md`.
- `claim_job(job_id) -> SyncJob | None` sets `SyncJob.claim_token`; `job_write(job)`,
  `save_progress(job)`, `job_guard.heartbeat(job)` (replaces `SyncJob.heartbeat()`) and
  `finish_job(job, ...)` match status RUNNING and the token, so a reclaimed worker gets
  `JobCancelled` and starts no follow-up. Pass the claimed job object, never an id.
- Every terminal transition goes through `_end_jobs`: it clears the token and turns `running`
  steps `failed`. All four `start_*` go through `_start_job(user, job_type)`, which builds the
  steps from `STEPS_BY_JOB_TYPE`. `job_guard.stale_before(now)` is the one stale cutoff (jobs
  and repository claims); `_stale_running(now)` the one dead-worker filter. Recovery moves dead
  RUNNING jobs to RETRYING and requeues PENDING/RETRYING jobs idle for
  `SYNC_STALE_AFTER_SECONDS + GITHUB_MAX_RETRY_DELAY` (`_requeue`).
- With `CELERY_TASK_ALWAYS_EAGER`, `run_tracked_job` decides as on the last attempt (no inline
  retry); tests of the retry path use `override_settings(CELERY_TASK_ALWAYS_EAGER=False)`.
- Repository claims: `claim_token` and `claimed_at` (claim age) on `Repository`; claim and
  release leave `lifecycle_changed_at` alone. `lifecycle.renew/hold/release/fail/complete` match
  the token and raise or no-op on `ClaimLost`; analysis returns `SKIPPED` when reclaimed.
- `ProfileAnalysisService(user, job=...)` drops a result older than the stored `analyzed_at`.
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**GitHub error resilience** (MVP+, fix release)  ✅ shipped in v0.12.5 (no ranking change)

Archived: `openspec/changes/archive/2026-10-21-github-error-resilience/`. Specs: deltas to
`github-data-sync`, `repository-analysis`, `github-authentication`, `api-platform`. Batch 5 of
`Bug_Backlog.md`.
- `GitHubClient`: a 403/429 whose message says secondary rate limit (or abuse detection), with no
  `Retry-After`, is `GitHubRateLimited(SECONDARY_LIMIT_DEFAULT_WAIT = 60)`. Redirects are followed
  up to `MAX_REDIRECTS = 3`, API origin only (scheme, host, port; else `GitHubClientError`); the
  ETag key stays the original URL. `for_user` turns `TokenDecryptionError` into `GitHubAuthError`.
  Public client methods (`@_parses_response`) raise `GitHubInvalidResponse` (a
  `GitHubClientError`) for a body that is not the expected JSON; callers never catch bare
  `KeyError`/`ValueError` for GitHub data.
- Sync: languages skip a repository on `SKIPPABLE` errors (metadata `languages_skipped`), the
  profile README step returns `skipped`, topics are stored by the repositories step (the topics
  step only marks progress), and the profile step also updates
  `GitHubAccount.username`/`avatar_url`. `fetch_identity` validates the payload
  (`identity_failed`, login must be a non-empty string). `parse_manifest` catches
  `RecursionError`.
- Repository analysis: ordered `ERROR_CODES` (`GitHubInvalidResponse` → `invalid_response`,
  `GitHubClientError` → `client_error` after its subclasses). Everything else still releases
  and re-raises.
- Refresh failures (also rejected app credentials): `lifecycle.record_refresh_failure(repo_id,
  code, since=started)` sets `lifecycle_error` and `Repository.refresh_failed_at` without
  changing state, skipping rows whose `lifecycle_changed_at >= since`; the backlog delays only
  STALE/DISCOVERED rows for `REPO_REFRESH_RETRY_MINUTES` (60); `complete`/`fail` clear it.
- Redis off the request path: `core/throttling.py` throttles count in a per-process
  `LocMemCache` after a cache error (`THROTTLE_CACHE_BACKOFF_SECONDS`, 30) and `SESSION_ENGINE`
  `db`. Worker-side ETag cache behavior without Redis is batch 11 (A-16).
- Review follow-ups V-1…V-7 and V-9 of `Bug_Backlog.md` are fixed in the same release (V-8 wontfix).
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Recommendation consistency** (MVP+, fix release)  ✅ shipped in v0.12.6 (no ranking change)

Archived: `openspec/changes/archive/2026-10-21-recommendation-consistency/`. Specs: deltas to
`recommendation-engine`, `recommendation-feedback`, `recommendation-evaluation`. Batch 6 of
`Bug_Backlog.md`.
- Scorable = `is_eligible` and `lifecycle.SCORABLE` (RECOMMENDABLE, STALE, REFRESHING): marking
  stale and claiming keep `is_eligible`. `load_candidates(profile, include_dismissed=False)`;
  the export passes `True`.
- Lock order (`services/locks.py`): job (`job_write`) → `lock_developer(user_id)` (profile row
  `select_for_update`) → dismissals/saves → recommendations → issues by pk → children. Save,
  unsave, dismiss, restore, `_persist` and `delete_github_data` lock the profile first;
  `record` locks only its recommendation row (skips when it is gone); `_store_issues` locks all
  issues it touches by pk first. New writers of recommendation or feedback rows must follow
  it. Events never reference a recommendation that may be gone (deferred FK fails at commit).
- Generation ranks uncut (`rank_pool(top_n=None)`); `_persist` drops dismissals, then cuts to
  `RECOMMENDATIONS_TOP_N`. A matched issue missing or re-analyzed (`IssueFeature.analyzed_at`)
  under the lock raises `IssuesChanged`; `run()` loads candidates once and re-ranks up to
  `MAX_ATTEMPTS = 3`, then `issues_changed`.
- `SyncJob.rerun_requested`: `start_recommendations` sets it on a RUNNING generation (a new
  job if it finished meanwhile) unless `rerun_if_running=False`;
  `rerun_recommendations_if_requested` is the task's `on_completed` hook; `claim_job` clears it.
- Freshness: `pool_changed` ignores STALE/REFRESHING repositories, `data_changed` takes the
  latest data time (`staleness.PART_FIELDS`, the one part → `*_synced_at` map); profiles with
  recommendations and no candidates are due; a failure within
  `RECOMMENDATION_FAILED_RETRY_MINUTES` (360) is not; the sweep starts with
  `rerun_if_running=False`, so an active generation is left alone.
- Feedback: save re-checks the recommendation and the dismissal under the lock
  (`Recommendation.DoesNotExist` → 404); dismiss records `unsaved`.
- Review follow-ups W-1…W-10 of `Bug_Backlog.md` fixed in the same release; main specs updated
  directly (the archived deltas predate them).
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Discovery and repository data** (MVP+, fix release)  ✅ shipped in v0.12.7 (no ranking change)

Archived: `openspec/changes/archive/2026-10-21-discovery-repository-data/`. Specs: deltas to
`repository-discovery`, `repository-analysis`. Batch 7 of `Bug_Backlog.md`.
- Rows are never deleted for a name: `lifecycle.release_name` renames the holder to
  `{full_name}~{github_id}` (`staleness.is_released_name`; its metadata counts as stale) and
  makes it ineligible `name_released` (INDEXED) until its analysis resolves it.
  Analysis fetches metadata by name and falls back to `get_repository_by_id` for a released
  name, a 404 or another ID. `hold(repo, fetched_name=...)` re-reads the locked row
  (`refresh_from_db(from_queryset=...)`, eligibility from current data) and raises `ClaimLost`
  when the name changed under a fetch without metadata.
- `upsert_repository(..., metadata_fetched=False)` for search results: `synced_at` only on
  create. Search stores each query's survivors in GitHub ID order (bulk repository locks are
  taken in GitHub ID order).
- `run(repo_id, parts)`: a FAILED retry fetches every part; otherwise stale parts ∩ `parts`,
  with metadata first for a released name. Nothing stale on a non-STALE row → release,
  SKIPPED (no transition stamp). Tests that force a part use
  `repo_fixtures.expire_parts`.
- Eligibility and RECOMMENDABLE/INDEXED change only in `services/repositories/lifecycle.py`.
  `recheck_eligibility(ids, now=)` (pool step) skips in-progress, FAILED, DISCOVERED and
  locked rows (`skip_locked`); STALE rows stay STALE.
- `not_code(..., has_dependencies=)`: no language → not code; a suspected list (`awesome-*`,
  excluded topic) is not code only once analyzed without manifest dependencies. Bulk callers
  annotate `has_dependencies_annotation()` and prefetch topics.
- Discovery steps: queries → search → interactions → pool → analysis. New metadata:
  `search_started_at` (older records are pruned at the pool step), `analysis_plan` (chosen
  once), `pool_eligibility_changed`, `pool_pruned_discoveries`. `pool_bands` may hold `other`.
  `PlannedQuery.core` has no star band. `ordering.pool_order(qs, *leading)` is the one
  candidate order (cap, analysis, API). The pool step writes inside `job_write`; pruning skips
  a run with no search and keeps records of `queries_skipped`.
- Backlog: `services/repositories/backlog.py` (`mark_stale`, `queue_batch`); its queued window
  is `job_guard.lost_before(now)`, shared with job recovery.
  `Repository.refresh_queued_at` holds a queued refresh back (abandoned claims excepted);
  `complete` and `fail` clear it. `lifecycle_changed_at` is non-null with a default.
- `DISCOVERY_STAR_BANDS` defaults to None: `queries.configured_star_bands()` derives the bands
  from `DISCOVERY_MIN_STARS` at call time (checks use it too); `core.W003` warns when the budget is
  not a multiple of the band count. Default `DISCOVERY_EXCLUDED_TOPICS` keeps generic topics
  (`list`, `books`): dependency evidence, not the topic list, keeps real code eligible.
- Review follow-ups X-1…X-6 of `Bug_Backlog.md` fixed in the same release; main specs updated
  directly (the archived deltas carry the same text).
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Frontend correctness** (MVP+, fix release)  ✅ shipped in v0.12.8 (no ranking change)

Archived: `openspec/changes/archive/2026-10-21-frontend-correctness/`. Specs: new `web-client`;
deltas to `recommendations-view`, `recommendation-feedback`, `issue-matching`,
`developer-profile`. Batch 9 of `Bug_Backlog.md`.
- `createQueryClient({ navigate })` (`src/app/queryClient.ts`) is the one client for the app
  and tests: retries only network errors and 5xx (twice), default `staleTime` 5 min (status
  queries 0), and any 401 except `/auth/me` ends the session → `/?auth_error=session_ended`
  through `navigate`; `isActive` lives in `src/app/jobTransitions.ts`; the landing
  page clears the remaining cache on mount (clearing before the navigation commits lets the
  dashboard refetch it).
- `fetchStatusAndRefresh` (`src/app/jobTransitions.ts`) runs inside each status `queryFn` and
  refreshes derived data once per newly finished job (sync → `['profile']`; generation → list,
  details, issues, saved, and since 0.12.12 the developer profile, skills and interests;
  discovery → generation status). No per-observer effects.
- `positiveId` and `DeadEnd` for detail routes; `useScrollToHash(ready)` for hash links to
  content that loads later; saved/hidden lists are infinite queries (50 per page, by cursor
  since 0.12.12).
- Browser tests: `scripts/e2e-backend.mjs` runs `e2e_seed` (creates, migrates, seeds
  `contribfinder_e2e`) then Django; Playwright starts web servers before `globalSetup`, so the
  seed lives there. CI job `e2e`.
- Sign-out mutations carry `meta: { endsSession: true }` (`ENDS_SESSION_META_KEY`), which
  suspends the 401 handler; new sign-out flows must set it. `DJANGO_READ_DOTENV=0` stops
  `base.py` reading `.env`; `scripts/e2e-backend.mjs` sets it and passes only `DATABASE_URL`.
  It spawns Django with `detached: false` (0.12.12): Playwright stops a web server by `SIGKILL`
  to its process group, and a detached Django kept the pipe open, so CI hung after the last
  test. Every CI job has `timeout-minutes`.
- Review follow-ups Y-1…Y-5 and Y-8 of `Bug_Backlog.md` fixed in the same release; Y-6 (in
  part), Y-7 in 0.12.12; Y-9, Y-10 in batch 11.
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Dev scripts, checks and migrations** (MVP+, fix release)  ✅ shipped in v0.12.9 (no ranking change)

Archived: `openspec/changes/archive/2026-10-21-dev-scripts-checks/`. Specs: new `developer-tooling`;
deltas to `api-platform`, `recommendation-engine`. Batch 10 of `Bug_Backlog.md`.
- Runners call `recordProcess()` (`child.mjs`), writing `.run/<script>-<pid>.json` with
  `{ pid, exe, marker }` (marker: the runner's script path) and removing it on exit;
  `stop.mjs` decides with the pure `matchStack(processes, records, repo, selfPid)`
  (`scripts/stack.mjs`): executable and marker must still match. A new runner only calls
  `recordProcess()`; a detached helper records itself with `{ pid, exe, marker }` (the WSL
  keep-alive: `wsl`, `sleep infinity`).
- Startup checks: scalar settings go through `_rule_errors(names, POSITIVE_INT |
  NON_NEGATIVE_INT | POSITIVE_NUMBER)`, mappings through `_keys_errors` (optional `item_ok`);
  the experience signal names are `services.profiling.experience.SIGNALS`.
- `runChild` tolerates an already-gone group and reports spawn errors; `waitPort` bounds each
  attempt by the remaining time; `scheduleFile(root)` (`env.mjs`) names beat's schedule.
- New check ids: `core.E050` (non-negative integer), `core.E051` (positive number); `core.E020`
  now also covers sync, job, GitHub, OAuth and repository integers; `core.E014` validates
  `EXPERIENCE_THRESHOLDS`. A new numeric setting needs a check in `sync_github_config_check` or
  its group.
- Seeds: `0002` activates v1 only when no other config is active; `0003` activates v2 only when
  nothing outside {v1, v2} is active. `tests/test_seed_migrations.py` round-trips them.
- `tests/test_privacy_coverage.py` fails for a new user-linked model until it is deleted by
  `delete_github_data` or kept on purpose, and its category is on `PrivacyPage.tsx`.
- `CELERY_TASK_IGNORE_RESULT = True`.
- A script that is also a CLI guards it with `isMain(import.meta.url)` (`env.mjs`, real paths),
  never `argv[1] === fileURLToPath(...)`. `scripts/uv.mjs` is a library, not a CLI.
- CI concurrency groups pushes by `github.sha` (a group keeps one pending run, so a shared group
  on `main` drops queued commits) and pull requests by ref with cancellation.
- Review follow-ups Z-2, Z-3, Z-6, Z-7 of `Bug_Backlog.md` fixed in the same release; Z-1 in
  0.12.12 (spec change), Z-4, Z-5, Z-8 and the `/simplify` skips Z-9, Z-10 in batch 11.
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Performance and cleanup** (MVP+, fix release)  ✅ shipped in v0.12.10 (no ranking change)

Archived: `openspec/changes/archive/2026-10-22-performance-cleanup/`. Spec: delta to
`github-data-sync`. Batch 11 of `Bug_Backlog.md` (A-18 wontfix: a shared cache scope would let
the user's repository responses outlive "delete my data").
- GitHub client: ETag cache calls go through `_cached` (`services/github/client.py`); an error
  marks the cache down for `GITHUB_CACHE_BACKOFF_SECONDS` (default 30) via
  `core.backoff.Backoff`, which `core/throttling.py` uses too (one instance each, the caller's
  logger). `github:ratelimit:*` is no longer written; deletion still purges the user's key for
  one release (keys from before the upgrade). `Backoff.call(fn, *args, fallback=)` is the one
  try/skip wrapper; `conftest.py` runs `Backoff.reset_all()` and clears the health client.
- `job_guard.merge_metadata(job, **values)`: PostgreSQL `metadata || values` under the claim;
  discovery progress uses it. `repositories.queries.latest_snapshot(prefix)` (sliced
  `Prefetch`, `to_attr="latest_snapshots"`) is the one way to read a repository's newest
  snapshot. `lifecycle.complete(..., topics=, has_dependencies=)` takes what the analysis just
  stored. `core.health._redis_client(url)` is cached per process.
- Test fixtures shared by import live in `tests/shared_fixtures.py` (`make_developer`,
  autouse `single_band`, `developer`, `public_client` registered as `client`), not
  `conftest.py`: a global `client` would replace pytest-django's. Ruff ignores F811 in `tests/`.
  `tests/checks_helpers.ids`; frontend `callsTo` in `src/test/render.tsx`.
- `killTree(pidOrPids)` (one `taskkill` for many); `parsePs` (`scripts/stack.mjs`) names a
  process by its first argument. (CRLF checkouts failing `format:check` on Windows: fixed by
  `.gitattributes` in 0.12.11.)
- `merge_metadata(job, values, **fields)` is used by every job service that writes metadata
  (sync, discovery, generation); `save_progress` stays for steps only.
- Review follow-ups Q-1, Q-2, Q-4, Q-5, Q-7…Q-9 of `Bug_Backlog.md` fixed in the same release;
  Q-3, Q-6 accepted; Q-10…Q-12 (`/simplify` skips) and notes P-1…P-5 (batch 16) open.
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Tooling and data hygiene** (MVP+, fix release)  ✅ shipped in v0.12.11 (no ranking change)

Archived: `openspec/changes/archive/2026-10-22-tooling-data-hygiene/`. Spec: delta to
`developer-tooling`. Batch 16 of `Bug_Backlog.md` (P-1…P-5) plus Q-10…Q-12.
- `scripts/redis.mjs` restarts a keep-alive that ends while the stack runs
  (`restartBudget`, `scripts/restarts.mjs`: 3 in 5 minutes); an intended stop sets `stopping`
  first. P-1's cause is still unknown; the log now shows the code in hex.
- `.gitattributes` `* text=auto eol=lf` (the index was already LF). `git checkout-index --force`
  does not rewrite clean-looking files; the README refresh deletes tracked files and checks
  them out again.
- Root `eslint.config.mjs` (scripts only) and `.prettierrc.json` (moved from `apps/frontend`;
  Prettier finds it upwards). CI's `api-contract` job runs root `npm ci`, `test:scripts`,
  `lint:scripts`, `format:scripts`.
- `api:export` runs through `scripts/manage.mjs`, so `npm run api:sync` needs no uv on PATH.
- `repositories.queries.SNAPSHOT_NEWEST_FIRST` is the one newest-snapshot order; the snapshot
  index is `(repository, -captured_at, -id)` (migration 0008). EXPLAIN: single-repository
  reads are index scan + limit; the `= ANY` prefetch still sorts (bitmap scan).
- `_update_metadata` wrappers removed (`merge_metadata(self.job, {...})`); tests import
  builders from `e2e.builders`.
- P-3 (flaky frontend tests) not reproduced in 8 runs under load; stays open.
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Freshness, paging and seed** (MVP+, fix release)  ✅ shipped in v0.12.12 (no ranking change)

Archived: `openspec/changes/archive/2026-10-22-freshness-paging-seed/`. Specs: deltas to
`web-client`, `recommendation-feedback`, `recommendation-engine`. `Bug_Backlog.md` Y-6, Y-7, Z-1
(open outside a batch), plus the CI e2e hang fix.
- A finished generation also refreshes the developer profile, skills and interests (every
  analysis ends in one: analysis → discovery → generation). Since 0.12.15 the status keys live
  under `['jobs']`, so it invalidates all of `['profile']` (see 0.12.15 below).
- `/saved` and `/dismissed` use `feedback.api.KeysetPagination` (`SavedPagination`,
  `DismissedPagination`, `time_field`): `cursor` = unpadded URL-safe base64 of
  `"<iso time with µs>|<pk>"`, rows strictly older than it, `count` the total, `next` carries the
  cursor (never `page`), `previous` null (always, since 0.12.17); without one `page` works as
  before. An unreadable cursor is 400 `invalid_cursor` (`InvalidCursor`). `usePagedList` reads `cursor`
  from `next`. Not a contract break (OpenAPI `1.0.0`).
- `0003_seed_v2_deterministic.seed` returns early when v2 is stored: a re-apply after a rollback
  never changes activation. Re-activating v2 over v1 is not a benchmark improvement (P@5), so it
  takes `activate_scoring_config v2-deterministic --force --reason ...` (0.12.13).
  `test_v2_seed_replaces_v1` deletes v2 first (an upgrade has none).
- Y-6 leaves data with no generation after it (failed discovery) cached up to 5 min.
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Config activation and loose ends** (MVP+, fix release)  ✅ shipped in v0.12.13 (no ranking change)

Archived: `openspec/changes/archive/2026-10-22-config-activation-loose-ends/`. Specs: deltas to
`recommendation-evaluation` (new "Activating a configuration"), `developer-tooling` (new
"Library scripts refuse to run as commands"). `Bug_Backlog.md` P-3, Q-10, `ideas.md` §15.
- `services/ranking/activation.activate(version, *, force, reason, via, user, request, judge)`:
  `stored_config` validation → already active is a no-op (no audit) → force needs a reason →
  `judge` (default `benchmark_judge`, looked up at call time so tests patch it; pinned
  `baseline.MIN_SCORE`/`TOP_N`, never settings) → one transaction locking every config row by
  pk, re-reading the active row (changed since judging → `ActivationError`) → audit. Forced, a
  comparison that cannot run (`ConfigError`, `DatasetError`) is recorded as `not compared: ...`
  instead of raised; `forced` is audited only when the rule was not met or not evaluated
  (0.12.14, S-1…S-4). Errors: `ActivationError`, `ActivationRefused(failures)`.
- Audit: `AuditEvent.Action.SCORING_CONFIG_ACTIVATED` (choices-only migration
  `accounts.0003`); allowed metadata `config_version`, `previous_version`, `forced`,
  `failures`, `via` (none identifying).
- P-3 cause: AppShell's lazy `LanguageChart` (Recharts) blocked the event loop ~1 s inside a
  random test on first import. `src/test/setup.ts` preloads it (since 0.12.15 through the
  `src/app/lazyLoaders.ts` registry).
- `refuseRun(import.meta.url)` (`env.mjs`) ends every library script (`child`, `env`, `stack`,
  `uv`, `restarts`): run directly they exit 1. A new library calls it too
  (`scripts/libraries.test.mjs` lists them).
- Q-10 accepted (bounded); the EXPLAIN is in `Bug_Backlog.md`.
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Signal and explanation fixes** (MVP+, fix release)  ✅ shipped in v0.12.14 (no ranking change)

No OpenSpec change: the code now follows the existing specs (`skill-detection`,
`developer-profile`, `recommendation-explanations`). `Bug_Backlog.md` B-14, B-15, B-16, D-7 of
batch 8; the rest of batch 8 changes specified behavior and needs a change.
- README badge URLs are `html.unescape`d before parsing. A shields.io `/badge/` path is split on
  `-` before decoding (`--` literal); the label always counts, the message only with no label or
  a technology label (`_SECTION_TITLE`, `built/made/powered/written`), so free-text messages
  (`code style-black`) add no skill (S-5).
- `ContributionInput.observed_at` (`last_contributed_at`, else the repository's push) is the one
  date for contribution evidence; skill and interest collectors both read it.
- `explain.reasons` skips a signal whose contribution is 0 (weight 0).
- `feedback.api.KeysetPagination` applies its own order (`-time_field, -pk`); views do not order.
  Test helper `shared_fixtures.active_configs()`.
- Review of 0.12.13/0.12.14 (`Bug_Backlog.md` batch 18): S-1…S-5 fixed here, S-8 accepted; S-6
  (admin activation runs the benchmark in the request), S-7 (page-mode `previous` link) and the
  `/simplify` skips S-9…S-11 (`ideas.md` §17) open.
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Fixes without a spec change** (MVP+, fix release)  ✅ shipped in v0.12.15 (no ranking change)

No OpenSpec change. `Bug_Backlog.md` D-12, D-13 (batch 8) and S-9…S-11 (batch 18).
- Issue difficulty measures the body without HTML comments (`classify._HTML_COMMENT`, template
  instructions, D-12); `labels._SCOPE` also strips a `[type]` prefix (D-13,
  `ISSUE_TAXONOMY_VERSION` 2026.10.3). Applied on the next issue fetch; baselines did not move.
- Job status query keys live under `['jobs']` (`recommendationStatusKey = ['jobs',
  'recommendations']`, `discoveryStatusKey = ['jobs', 'discovery']`); sync stays
  `['sync', 'status']`. A finished generation invalidates `['profile']`, a finished sync
  `['profile']` and `['jobs']`, restore also invalidates the generation status, delete-data
  removes `['jobs']`. A status key never goes under a prefix its own job invalidates.
- Lazy components only through `src/app/lazyLoaders.ts` (`lazy(lazyLoaders.X)`, never a bare
  `lazy()`); `src/test/setup.ts` awaits `preloadLazyComponents()`.
- Indexes `saved_keyset_idx (user, -saved_at, -id)`, `dismissed_keyset_idx (user,
  -dismissed_at, -id)` (`feedback.0003`).
- Open in batch 18: S-6 needs a decision (tracked job, or the admin points to the command); S-7
  needs an OpenSpec change (design D2 of `freshness-paging-seed` keeps the page `previous`).
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Signal and explanation accuracy** (MVP+, fix release)  ✅ shipped in v0.12.16 (no ranking change)

Archived: `openspec/changes/archive/2026-10-24-signal-explanation-accuracy/`. Specs: deltas to
`recommendation-engine`, `recommendation-explanations`, `issue-matching`, `issue-analysis`.
`Bug_Backlog.md` D-8, D-9, D-15…D-18 of batch 8 (plus spec text for D-7, D-12, D-13); batch 8
keeps B-6 and D-11, which wait for K-1.
- Relevance gate: `score.has_relevance(signals, weights)` (value and weight above 0, never the
  rounded `Scored.relevance`); `score_candidate` stores it as `Scored.relevant`, `rank` reads
  it, and `rank_pool` passes the weights for the issue preselection (`is_relevant` removed in
  0.12.23).
- `issue_fit` evidence holds `technology_count`; `_issue_availability` picks technology / label
  only / mixed wording, and evidence without the key reads as all technology. An unknown-difficulty
  issue with a difficulty fit above 0 gets a `difficulty` reason with `estimated: False`.
- `ISSUE_DIFFICULTY` keys `several_technologies` and `min_votes` (defaults 2, `core.E040`);
  `classify.MIN_VOTES` is gone. `ISSUE_TAXONOMY_VERSION` stays 2026.10.3.
- `config.validate`: openness points sum to at most 1 (tolerance 1e-6).
- `ScoringConfig.save()` raises `ImmutableConfig` (a `ValidationError`) when a stored row's
  `FIXED_FIELDS` (version, weights, params) change; `update_fields` without them skip the check;
  `QuerySet.update` and migrations bypass it (activation and seeds touch `is_active` only). The
  admin shows the three read-only for every saved row. Tests needing other numbers create a
  new version.
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Saved and hidden list links** (MVP+, fix release)  ✅ shipped in v0.12.17 (no ranking change)

Archived: `openspec/changes/archive/2026-10-24-keyset-paging-links/`. Spec: delta to
`recommendation-feedback`. `Bug_Backlog.md` S-7 (batch 18).
- `KeysetPagination` pages forward only: `previous` is always null, so every link it hands out
  is a cursor link. `cursor` together with `page` (any value) is 400 `cursor_with_page`
  (`CursorWithPage`), checked before the cursor is decoded; `page_size` works in both modes.
- `saved_list` and `dismissed_list` document `error_responses(400, 401)`. Not a contract break
  (OpenAPI `1.0.0`); the SPA never read `previous`.
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Activation by command only** (MVP+, fix release)  ✅ shipped in v0.12.18 (no ranking change)

Archived: `openspec/changes/archive/2026-10-24-activation-command-only/`. Spec: delta to
`recommendation-evaluation`. `Bug_Backlog.md` S-6 (batch 18, option B).
- `ScoringConfigAdmin` has no `activate` action; its change page has a read-only `activation`
  field naming `npm run manage -- activate_scoring_config <version>` (or saying it is active).
  No benchmark comparison runs inside a web request.
- `activation.activate(version, *, force, reason, judge)`: `via`, `user` and `request` are gone;
  audit metadata `via` is always `"command"` (older admin entries keep `"admin"`).
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Evaluation confidence** (MVP+)  ✅ shipped in v0.12.19 (no ranking change)

Archived: `openspec/changes/archive/2026-10-24-evaluation-confidence/`. Spec: delta to
`recommendation-evaluation` (new "Uncertainty of a comparison"). `ideas.md` §3 significance
testing.
- `services/evaluation/bootstrap.paired(baseline, candidate, *, resamples, seed) -> Interval`
  (`diff`, `low`, `high`, `not_better`, `marked`): paired over developers, percentile interval by
  nearest rank (rounded outwards), one `random.Random(seed)` per call. Defaults
  `DEFAULT_RESAMPLES = 10_000`, `DEFAULT_SEED = 20261024`.
- `DeveloperResult.values` holds the unrounded metrics; `runner.uncertainty(baseline,
  candidate, ...)` pairs by developer id. `compare`, activation and `baselines.json` never read
  the intervals.
- `evaluate_ranking` prints one block per candidate and dataset; `--resamples`, `--seed`; JSON
  `comparisons`. On `benchmark-v1`, v2 vs v1 NDCG@10 +0.0195 [-0.0023, +0.0501], not marked.
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search); decide then whether
  the improvement rule also needs a marked NDCG@10.

**Feedback report** (MVP+)  ✅ shipped in v0.12.20 (no ranking change)

Archived: `openspec/changes/archive/2026-10-24-feedback-report/`. Spec: delta to
`recommendation-evaluation` (new "Feedback report"). `ideas.md` §4 online report per config.
- `services/evaluation/feedback_report`: `load(since, versions)` (one `values_list` query),
  `build(events, *, minimum, since_days)` (pure). Buckets `1-5, 6-10, 11-20, 21+`;
  `POSITIVE` = saved, opened_repository, opened_issue; `DECISIVE` adds dismissed. Group share
  `None` below `minimum` (default 10). Adjusted share: bucket shares weighted by every config's
  decisive actions per bucket, over the buckets where the config has a share.
- Events with a blank `config_version` or null `rank` are `unattributed`. User ids only count
  distinct users; the JSON holds no identifiers (test walks every key).
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Feedback report: match labels** (MVP+)  ✅ shipped in v0.12.21 (no ranking change)

Archived: `openspec/changes/archive/2026-10-24-feedback-report-labels/`. Spec: delta to
`recommendation-evaluation` ("Feedback report"). `ideas.md` §4 label calibration.
- `Event.match_label` (default ""); `LabelRow` per `LABELS` (strong, good, partial), raw shares
  through the shared `_tally`; `calibration(rows) -> Calibration(verdict, higher, lower)`:
  `ordered` (ties included), `not ordered` with the first out-of-order pair, `not enough data`
  under two shares. Unlabeled attributed events stay in the bucket rows only.
- JSON per config: `labels`, `calibration`. Changing `params.bands` stays a ranking change.
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Dismiss reasons** (MVP+)  ✅ shipped in v0.12.23 (no ranking change)

Archived: `openspec/changes/archive/2026-10-26-dismiss-reasons/`. Specs: deltas to
`recommendation-feedback`, `recommendation-evaluation` ("Feedback report"). `ideas.md` §4.
- `feedback.DismissReason` (`not_my_stack`, `too_big`, `inactive`, `already_know`);
  `DismissedRepository.reason` and `RecommendationFeedback.dismiss_reason`, blank when none
  (`feedback.0004`). `services.feedback.dismiss(user, recommendation, reason="")`; an already
  hidden repository keeps its stored reason.
- `DismissView` validates `DismissSerializer` (empty body = no reason); OpenAPI enum name
  `DismissReasonEnum` (`ENUM_NAME_OVERRIDES`). The hidden list's `reason` is null when blank.
- Frontend: `useDismiss().mutateAsync({ id, reason? })` sends a body only with a reason;
  `DismissReasonMenu` (`RecommendationActions.tsx`) is a home-made `role="menu"` (no new
  dependency): Escape returns focus to its button, a click elsewhere leaves focus there, and it
  stays closed while a dismiss is pending. Labels live in `features/feedback/messages.ts`.
  Playwright matches names by substring: locate the plain button with
  `{ name: 'Dismiss', exact: true }`.
- `feedback_report`: `Event.dismiss_reason`, `ConfigRows.dismiss_reasons` (most frequent first,
  `none` last), JSON `dismiss_reasons`; unattributed dismissals (no snapshot, or rank below 1)
  are counted by reason on their own line (`unattributed_dismiss_reasons`). Shares unchanged.
  `load` streams events unordered; buckets and labels share one accumulator (`_add`, `_rows`).
- Review fixes in the same release (`Bug_Backlog.md` batch 19, T-1…T-10):
  - Issue reasons come from one per-part `contrib` dict and need a contribution above 0; the
    unknown-difficulty text is "Difficulty not estimated". `MatchedIssue.mentions_technology`.
  - `ScoringConfig.save` compares the fixed fields as stored JSON.
  - `classify.LEVEL_VOTERS` lists which signals vote for each level: `MAX_LEVEL_VOTES` (4)
    bounds `min_votes` (`core.E040`); `core.W004` warns when a level is unreachable (3 or 4:
    intermediate has two voters). A test checks the table against the classifier.
  - Bootstrap: `bootstrap.draws(n, ...)` once per comparison, shared by its metrics
    (`paired(..., drawn=)`); `Interval.as_dict()`. `DeveloperResult.metrics` is a property of
    `values`. `KeysetPagination` builds one response in both modes. `config.SUM_TOLERANCE`.
  - Open from the review: T-11 (issue relevance ignores weights, waits for K-1), T-12 (rank 0
    storable; needs a constraint).
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Setup readiness** (MVP+)  ✅ shipped in v0.12.24 (no ranking change)

Archived: `openspec/changes/archive/2026-10-26-setup-readiness/`. Specs: deltas to
`repository-analysis` ("Repository data collection"), `recommendations-view` (detail endpoint,
dashboard cards, detail page). `ideas.md` §8.
- `services/repositories/setup.py` (pure): marker tables, `detect(root, workflows) ->
  SetupFacts(ci, tests, dev_environment, docker_compose)`, `needs_workflows(root)` (a `.github`
  dir and no other CI marker). Names match lowercased, by entry type.
- The analysis' `dependencies` part lists the root once (`read_manifests(client, name, root)`),
  lists `.github/workflows` only when `needs_workflows` (`GitHubClient.list_contents`), and
  `_store` writes `Repository.has_ci`, `has_tests`, `has_dev_environment`,
  `has_docker_compose` (nullable; `repositories.0009`) with `dependencies_synced_at`.
- `SetupSerializer` as `setup` on list items and the detail. Frontend: `setupLine` and
  `SETUP_TEXT`/`SETUP_LABELS` (`features/recommendations/messages.ts`); cards list only facts
  found, the detail page reads Found / Not found / Not available (never "No").
- A test fails if any file under `services/matching`, `ranking`, `evaluation` or `discovery`
  reads a setup field: they are shown, never scored. Test fixture: `mock_repo_api(root=...,
  workflows=...)`.
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Discovery yield report** (MVP+)  ✅ shipped in v0.12.25 (no ranking change)

Archived: `openspec/changes/archive/2026-10-27-discovery-search-yield/`. Spec: delta to
`repository-discovery` ("Candidate search", new "Discovery yield report"). `ideas.md` §12.
- `PlannedQuery.band` (label with more than one band, `""` with one; older stored plans load).
- `_step_search` writes `query_yield[key] = {source, band, results, rejections, recorded}` (or
  `{source, band, refused: true}` for a 422) in the same `merge_metadata` call as
  `queries_done` / `queries_skipped`. No query text; totals unchanged.
- `services/discovery/yield_report.py`: `load(since)` (finished discovery jobs, one query,
  unordered), `build(runs)` (pure; rows per strategy, band and both; `all` = single band),
  `as_dict()`. Command `repositories/management/commands/discovery_report.py` (the app's first
  management command).
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search); acting on the
  report (§12) waits for it.

**Post-analysis pool cleanup** (MVP+)  ✅ shipped in v0.12.26 (no ranking change)

Archived: `openspec/changes/archive/2026-10-26-post-analysis-pool-cleanup/`. Spec: delta to
`repository-discovery` ("Candidate pool maintenance"). `ideas.md` §11; `Bug_Backlog.md` X-9.
- `_step_analysis` keeps `analysis_succeeded` (ids with outcome `analyzed`) and ends, inside
  `job_write`, with `_remove_not_code(pool, succeeded)`; records `analysis_not_code`.
- `_record_pool(extra)` records `pool_size` and `pool_bands` from the current pool: the pool
  step and the cleanup both call it, so the final metadata describes the pool the run leaves.
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Data versions** (MVP+)  ✅ shipped in v0.12.27 (no ranking change)

Archived: `openspec/changes/archive/2026-10-27-data-versions/`. Specs: deltas to `sync-jobs`
(new "Data versions endpoint"), `web-client`. `ideas.md` §14; `Bug_Backlog.md` Y-6 (S-8
narrowed).
- `services/data_versions.versions(user)`: `github` = last completed sync, `profile` =
  `DeveloperProfile.analyzed_at`, `recommendations` = the latest of the last completed
  generation and the newest `staleness.PART_FIELDS` time of the user's recommended or saved
  repositories. Read-only, from stored times (no counter to bump). `GET /api/v1/sync/versions`
  (`DataVersionsView`, `sync_versions`); OpenAPI stays `1.0.0`.
- `src/app/dataVersions.ts` (fixed in 0.12.31, below): `dataVersionsKey = ['versions']`, `AREA_KEYS`, `changedAreas`,
  `useDataVersions` (pure `queryFn`; compares in an effect on `data` against the last value it
  saw, since 0.12.31; no previous value refetches nothing),
  `refreshDataVersions`. `SignedInLayout` observes it and refetches it on every route change;
  `staleTime: 0` covers focus. Status refreshes: sync → versions and `['jobs']`, discovery →
  versions and the generation status, generation → versions. Delete-data removes the key.
- Tests: `mockFetch` answers `/sync/versions` with the fixed `DATA_VERSIONS` unless a test
  passes its own; `changingVersions()` moves areas forward.
- No timer: a background refresh shows on the next focus, route change or finished job.
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**New seeds stored inactive** (MVP+)  ✅ shipped in v0.12.28 (no ranking change)

Archived: `openspec/changes/archive/2026-10-27-new-seeds-inactive/`. Spec: delta to
`recommendation-engine` ("Versioned scoring configuration"). `ideas.md` §15.
- A seed after `v2-deterministic` calls `recommendations/migrations/_seeding.py`
  (`from . import _seeding`): `store_inactive(apps, *, version, description, weights, params)`
  forward (a stored version is left as it is), `remove_unused(apps, *, version)` in reverse
  (deletes only an inactive version without recommendations). The leading `_` keeps it out of
  the migration loader; it is frozen (new behavior = new function). Numbers stay frozen copies
  in the migration.
- `tests/test_seed_migrations.py` `ACTIVATING_SEEDS = {v1, v2}`; the migrated test database must
  have only `v2-deterministic` active and every stored configuration valid. Activation stays
  `activate_scoring_config` (README "Evaluating a ranking change" lists the steps).
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Rank constraint** (MVP+, fix release)  ✅ shipped in v0.12.29 (no ranking change)

Archived: `openspec/changes/archive/2026-10-27-rank-constraint/`. Specs: deltas to
`recommendation-engine` (new "Stored ranks start at 1"), `recommendation-feedback` (new
"Feedback rank snapshot"). `Bug_Backlog.md` T-12.
- `CheckConstraint`s `recommendation_rank_positive`, `recommended_issue_rank_positive`
  (`rank >= 1`) and `feedback_rank_positive` (null or `>= 1`); migrations
  `recommendations.0005`, `issues.0002`, `feedback.0005` repair first (a developer's or
  recommendation's group with a rank 0 shifts up by one; an event's rank 0 becomes null),
  never delete. Generation writes through `bulk_create`, so only the database sees every writer.
- The repair is tested on the real upgrade path: migrate back before the three migrations,
  store rank 0 rows, migrate forward (`test_upgrade_repairs_rank_0_and_adds_the_constraints`).
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Content Security Policy** (MVP+)  ✅ shipped in v0.12.30 (no ranking change)

Archived: `openspec/changes/archive/2026-10-27-content-security-policy/`. Specs: deltas to
`api-platform` (new "Content Security Policy"), `web-client` (new "Content Security Policy in
the built app"). `ideas.md` §5.
- `core.csp.ContentSecurityPolicyMiddleware` (after `SecurityMiddleware`) sets the header when
  absent: JSON media types (`is_json`) get `CONTENT_SECURITY_POLICY_API` (deny-all), anything
  else `CONTENT_SECURITY_POLICY_HTML` (same-origin, inline styles for the admin). Check
  `core.E060` refuses an empty or non-string policy.
- SPA: `apps/frontend/csp.config.ts` holds `CONTENT_SECURITY_POLICY` and the build-only plugin
  (`apply: 'build'`, meta tag `head-prepend`); `csp.config.test.ts` also checks `dist/index.html`
  when a build exists. A new script, image or API origin must be added there, or the built
  app breaks while the dev server (no policy) still works.
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Data versions fixes** (MVP+, fix release)  ✅ shipped in v0.12.31 (no ranking change)

Archived: `openspec/changes/archive/2026-10-27-data-versions-fixes/`. Specs: deltas to
`sync-jobs` ("Data versions endpoint"), `web-client` (both refresh requirements).
`Bug_Backlog.md` batch 20 (review of 0.12.24–0.12.30): U-1…U-3, U-5…U-7 fixed, U-4 accepted,
U-8 wontfix.
- `github` = the last *finished* sync (COMPLETED or FAILED; a failed sync may have stored
  data); `recommendations` still counts completed generations only.
- `AREA_KEYS.recommendations` includes `['profile', 'dismissed']`. A finished discovery refetches
  only the generation status. The versions `queryFn` is pure and the comparison runs in an
  effect on `data` (a cancelled or joined fetch cannot invalidate twice); call
  `useDataVersions` from one component only. Delete-data `resetQueries` the versions (never
  `removeQueries` an observed query). `versions()` is four reads since 0.12.44 (one `SyncJob` aggregate, plus the latest list change).
- `DiscoveryService._remove_not_code` returns the `RepositoryCandidate` count from
  `delete()`'s per-model counts (the total includes cascaded discovery records).
- Carry-over: K-1 unchanged (judge `real-a-v2` before any ranking search).

**Signal fixes** (MVP+, fix release)  ✅ shipped in v0.12.32 (no ranking change)

No OpenSpec change. `Bug_Backlog.md` B-6, D-11 (rest of batch 8), T-11 (batch 19); P-1 accepted.
- `experience.estimate_experience`: the level is the rounded mean with halves up, in integers
  (`2·total < n` beginner, `2·total < 3n` intermediate), as the docstring says (B-6).
- `classify.contribution_type`: the title keyword earliest in the title wins; `KEYWORD_TYPES`
  order only breaks a tie (D-11). `ISSUE_TAXONOMY_VERSION` 2026.10.4.
- `MatchedIssue.relevant` and `mentions_technology` come from the per-part contributions, as
  the reasons do (T-11); `issue-matching` spec "Issue relevance" edited directly.
- Benchmarks store experience levels and issue types/difficulties, so none of these move the
  baselines; stored profiles and issues change on their next analysis or fetch.
- Open items: none. Known gaps K-1…K-5 remain.

**JSON report writer** (MVP+, cleanup)  ✅ shipped in v0.12.33 (no ranking change)

Archived: `openspec/changes/archive/2026-10-28-json-report-writer/` (no spec change,
`skip_specs`). `Bug_Backlog.md` T-14, `ideas.md` §15.
- `core/reports.py`: `json_text(data)` (indent 2, `ensure_ascii=False`, trailing newline) and
  `write_json(out, data, *, what)` (creates folders, UTF-8, `OSError` →
  `CommandError("<what> not written to <out>: ...")`). Every management command that writes
  JSON uses it (`evaluate_ranking`, `feedback_report`, `discovery_report`,
  `export_benchmark_developer`, `import_judgments`, `build_benchmark`, `e2e_seed`); a new one
  must too. Not used for `benchmark_sheet` (CSV) or `baselines.json` (`services/evaluation/baseline.py`).

**Dependency audit** (MVP+, platform)  ✅ shipped in v0.12.34 (no ranking change)

Archived: `openspec/changes/archive/2026-10-28-dependency-scanning/`. Spec: delta to
`developer-tooling` (new "Dependencies are audited for known vulnerabilities"). `ideas.md` §5.
- `scripts/audit.mjs` (pure parts tested in `audit.test.mjs`): `pythonFindings`, `npmFindings`,
  `validateAccepted`, `unusedAccepted`, `failing`. pip-audit repeats an advisory once per fixed
  version; findings are keyed by advisory id. npm severities below high are reported only.
  Environment markers are stripped from the export (`withoutMarkers`: pip-audit drops a
  requirement whose marker is false on the host, so Linux CI skipped Windows-only packages); a
  package pip-audit skips fails.
- Workflow `audit.yml` installs nothing; its concurrency group includes the event, so the
  weekly run never replaces a push run.
- First audit: certifi, djangorestframework 3.18.3, shell-quote (via concurrently), vite 8.3.5,
  zod 4.6.7, undici 8.12.3, source-map-js 1.2.2 upgraded; nothing accepted.
- Review of 0.12.32–0.12.34 (`Bug_Backlog.md` batch 21): M-1…M-3, M-9…M-11 fixed here; the
  rest accepted or wontfix. A malformed report goes through `asAuditError` (exit 2, no stack).

**Labeled-issue fetch** (MVP+, ranking-visible through data)  ✅ shipped in v0.12.35

Archived: `openspec/changes/archive/2026-10-28-labeled-issue-fetch/`. Spec: delta to
`issue-ingestion` ("Issue collection"). `ideas.md` §7.
- `list_open_issues(full_name, *, label=None)`: with a label, `labels=<label>` and one page
  (`labels=a,b` would require both). The `issues` part reads the recent listing, then one
  labeled listing per `ISSUES_ENTRY_LABELS` entry (default `good first issue`, `help wanted`;
  check `core.E041`) **only when the recent listing is truncated** (an untruncated one holds
  every open issue; 410 reads as empty). `merge_issue_pages` (analysis.py): recent first, then
  unseen by GitHub ID; `issues_truncated` describes the recent listing only. Any listing
  failing fails the part and keeps the stored issues.
- No scoring or config change; the benchmark stores issues, so baselines cannot move (design
  D6). Local measurement (read-only): 50 of 473 pooled repositories capped; 84 entry issues
  stored before; 24 repositories gain 550 more (390 updated within `ISSUE_MAX_AGE_DAYS`).
- Tests register labeled `respx` routes before the generic issues route (first match wins).
- Review (`Bug_Backlog.md` batch 22): names trimmed in `base.py` (`env.list` keeps spaces after
  commas); `_between_parts` before each labeled listing; N-4…N-7 accepted.
- Comma-separated settings go through `env_list(name, default)` in `base.py` (trimmed, empty
  items dropped), never bare `env.list` (N-8).

**Released-name refresh** (MVP+)  ✅ shipped in v0.12.36 (no ranking change)

Archived: `openspec/changes/archive/2026-10-29-released-name-refresh/`. Spec: delta to
`repository-analysis` ("Background refresh"; edited directly after the review). `ideas.md` §13.
- `lifecycle.release_name` returns the holder pks; `storage.upsert_repository` passes them to
  `backlog.queue_released(pks, timezone.now())`: pooled rows not IN_PROGRESS/FAILED/queued are
  stamped `refresh_queued_at` in the caller's transaction, and `sync_repository.delay` is sent
  `on_commit`. Nothing without app credentials or under `CELERY_TASK_ALWAYS_EAGER`.
- `lifecycle.NameChanged(ClaimLost)`: `hold(fetched_name=...)` raises it; the analysis releases
  and calls `queue_released([pk], ..., requeue=True)` (its own stamp no longer counts) (L-1).
- `backlog.AUTH_INVALID` (`github_auth_invalid`) within `REPO_REFRESH_RETRY_MINUTES` holds the
  immediate refresh back; other refresh failures do not (L-2). `_pick`, `_not_queued`,
  `_refresh_failed` are shared with `queue_batch` (L-4). Review: `Bug_Backlog.md` batch 23.

**Route-level id validation** (MVP+, refactor)  ✅ shipped in v0.12.37 (no ranking change)

Archived: `openspec/changes/archive/2026-10-30-route-id-validation/` (no spec change,
`skip_specs`). `ideas.md` §14.
- `RouteId({ invalid, children: (id) => ReactNode })` (`src/routes/RouteId.tsx`) is the one
  place a detail route's `:id` is validated (`positiveId`, private to it since `/simplify`): invalid → `DeadEnd` with `invalid`,
  no request; valid → `children(id)` in a `Fragment` keyed by the id (remount per id: scroll-to-hash and
  page state reset; `RouteId.test.tsx` guards it). A new
  detail route wraps its page the same way in `routes.tsx`.
- Detail pages take `{ id: number }`; `useRecommendation`/`useIssue` trust their argument (no
  `enabled` guard). Review: `Bug_Backlog.md` batch 24 (RT-3…RT-5 open).

**Browser tests on the production build** (MVP+, platform)  ✅ shipped in v0.12.38 (no ranking change)

Archived: `openspec/changes/archive/2026-10-30-e2e-production-build/`. Spec: delta to
`web-client` ("End-to-end coverage of the main flows"). `ideas.md` §14.
- `playwright.config.ts`: the frontend server runs `vite build --outDir dist-e2e --emptyOutDir`
  then `vite preview --outDir dist-e2e --port 5174 --strictPort` (timeout 180 s);
  `E2E_DEV_SERVER=1` runs the dev server (local only, no policy). `dist-e2e` is in
  `.gitignore`, the ESLint ignores and `.prettierignore`.
- `vite.config.ts`: one `proxy` constant for `server.proxy` and `preview.proxy`.
- `e2e/fixtures.ts`: auto fixture `policyViolations` collects, on `context.on('console')`,
  errors containing `Content Security Policy`, yields `{ seen, take() }` and fails the test with
  any not taken;
  every spec imports `test` from `fixtures.ts`. Canary `e2e/policy.spec.ts` (skipped under
  `E2E_DEV_SERVER=1`) blocks a foreign image and `take()`s the violation (expected `img-src` from
  `CONTENT_SECURITY_POLICY`). The preview runs with `--host localhost` (e2e command, not
  `vite.config.ts`); the frontend server pipes stdout. Review: batch 25. A new script, image or API origin missing from `csp.config.ts` now fails CI.
- Task 3.3 closed: CI (e2e included) green on `main` after the push. No carry-overs.

**Settings fixes, review sweep: config** (MVP+, fix release)  ✅ shipped in v0.12.39 (no ranking change)

Archived: `openspec/changes/archive/2026-10-30-config-review-fixes/` (no spec change,
`skip_specs`). `Bug_Backlog.md` batch 26 (CFG-1…CFG-20), the first module of the full review
sweep (workflow in `Bug_Backlog.md`). Also `LICENSE` (MIT), `SECURITY.md`, SRS files untracked.
- `DJANGO_READ_DOTENV`: unset/true reads `.env`, `0` skips it (e2e), `DATABASE_URL` (the test
  settings) takes only that key, via `_dotenv_value(path, key)` (django-environ's parser into a
  local mapping, never `os.environ`). Local pytest thus matches CI except `REDIS_URL`, which CI
  sets.
- Settings helpers in `base.py`: `env_list` (commas), `env_words` (spaces or commas),
  `env_json(name, default)` (blank = default, invalid → `ImproperlyConfigured` naming it),
  `env_mapping(name, defaults)` (JSON object merged over defaults). New JSON settings use them,
  never bare `env.json`.
- `CELERY_BROKER_TRANSPORT_OPTIONS` (one dict after `GITHUB_MAX_RETRY_DELAY`):
  `socket_timeout` ≥ 2 s, `visibility_timeout = max(3600, 2 * GITHUB_MAX_RETRY_DELAY)`.
  `CONN_HEALTH_CHECKS = True`. `LOG_LEVEL` sets root and `django`; `django.db.backends` stays at
  INFO (no SQL parameters in logs).
- `config/exceptions.py`: dict detail → default message plus `details`; list detail → message.
- CFG-7 (500s bypass `got_request_exception`) and CFG-8 (production re-reads `REDIS_URL`)
  accepted.

**Core fixes, review sweep: core** (MVP+, fix release)  ✅ shipped in v0.12.40 (no ranking change)

Archived: `openspec/changes/archive/2026-10-30-core-review-fixes/`. Spec: delta to
`api-platform` ("Configuration validated at startup"). `Bug_Backlog.md` batch 27 (CORE-1…CORE-10),
the second sweep module. `/simplify` and the fix-diff `/code-review` were skipped (owner).
- `core.startup.run_startup_checks`: `checks.run_checks(include_deployment_checks=True)`;
  silenced messages dropped first, serious ones block, the rest are logged.
- `core/checks.py`: `NUM_PROXIES` in `NON_NEGATIVE_INT_SETTINGS`; query shares need a positive
  total (`core.E022`); CSP values without control characters (`core.E060`); `REPO_STALE_AFTER`
  items positive (`core.E023`); `_between(value, low, high)` for ranged numbers, so a wrong type
  is an error, never a `TypeError`. Strategy and part keys come from `queries.STRATEGIES` and
  `staleness.PARTS`, imported inside the check (they import models).
- `core/logging.py`: keys match at the end of a longer name (`_NAME`); keys include `secret`,
  `password`, `sessionid`, `csrftoken`, `encryption_keys`; `key=value` stops at `;` (cookies).
- `core.reports.write_json`: serialize first, temporary file in the target folder, `os.replace`.

**Account fixes, review sweep: accounts** (MVP+, fix release)  ✅ shipped in v0.12.41 (no ranking change)

Archived: `openspec/changes/archive/2026-10-30-accounts-review-fixes/`. Specs: deltas to
`github-authentication` ("Handle the authorization callback", "Disconnect GitHub", "Audit trail
for sensitive account actions"), `data-controls` ("Delete account"). `Bug_Backlog.md` batch 28
(ACC-1…ACC-20; ACC-4 accepted, ACC-17 in part). ACC-11…ACC-20 came from a `/code-review` that
narrowed to the uncommitted diff and were fixed before commit.
- `services/accounts.py`: `disconnect_github(user, request) -> "queued" | "not_connected"` and
  `delete_account(user, request)`, each one `@transaction.atomic` around the shared `_leave` (data deletion, audit,
  anonymization and `user.delete()` all or nothing); views add only `logout`.
- `services.github.accounts`: `queue_revocation(encrypted, github_id, *, grant)` (the one way to
  revoke: `transaction.on_commit(..., robust=True)`, so a broker error is logged, never raised)
  and `revoke(encrypted, github_id, *, grant)`: a token still stored for `github_id` is never
  revoked, and once the user signed in again only the old token goes (never the grant); a token
  under a removed key is logged and skipped. Disconnect/deletion queue `grant=True` with the
  GitHub ID, a replaced token `grant=False`, a refused sign-in `refuse_token` (`grant=True`, no ID).
- Task `github.revoke_later(encrypted, github_id, grant)`: retries through
  `services/github/retry.decide_retry` (`REVOCATION_ATTEMPTS = 4`; `oauth._revoke` raises
  `GitHubTransientError` for network, 5xx and 429, `OAuthError` otherwise); a final failure
  records `AuditEvent.Action.GITHUB_REVOCATION_FAILED` (reason only, no user, `accounts.0005`).
  `github.revoke_replaced_token` only forwards messages queued before 0.12.41.
  Nothing on the request path calls GitHub (invariant 3).
- `link_github_account` raises `AccountInactive` for a deactivated user before writing anything;
  the callback maps it to `refuse_token`, audit `account_inactive`, `failed`; any other exception
  while linking or logging in → audit `internal_error`, `failed`. No
  `throttle_scope` on the callback.
- `AuditEventAdmin`: no add/delete, `list_select_related`; index `auditevent_created_idx`
  (`accounts.0004`). Beat `clear-expired-sessions` (daily) → `accounts.clear_expired_sessions`.
- Disconnect response `revocation`: `queued` | `not_connected` (`revoked`, `failed` kept in the
  enum, unused; OpenAPI `1.0.0`).

**GitHub app fixes, review sweep: github** (MVP+, fix release)  ✅ shipped in v0.12.42 (no ranking change)

Archived: `openspec/changes/archive/2026-10-31-github-review-fixes/`. Specs: deltas to
`data-controls` ("Delete GitHub-derived data"), `sync-jobs` ("Synced data endpoints").
`Bug_Backlog.md` batch 29 (GH-1…GH-15; GH-6, GH-9, GH-12, GH-14, GH-15 accepted, GH-11 wontfix).
- `services/accounts.delete_github_data(user, request)`: `@transaction.atomic` around
  `data_deletion.delete_github_data` and the `github_data_deleted` entry; the view only calls it.
  Same name as the routine: import the module (`accounts.delete_...`), never the bare name.
- `core/admin.NoAddDeleteAdmin[M]` (no add, no delete) for `AuditEventAdmin`, `GitHubAccountAdmin`,
  `GitHubProfileAdmin`. The admin thus cannot delete a User with GitHub data (cascade);
  `delete_account` is the path (GH-9).
- `services/github/retry.attempt_number(executed, max_attempts, *, eager)` is the one "eager =
  last attempt" rule (`run_tracked_job`, `revoke_later`). `revoke_later` logs a traceback for
  `internal_error` except `OAuthError` (GitHub refusing).
- `RepositoryPagination.max_page_size` is a property: `max(100, GITHUB_SYNC_MAX_REPOS)`.
  `useRepositories` keeps `page_size=100` and fetches each `next` by its own query (with the
  query's `signal`) into one page with the first `count`. `RepositoryListView` has no `distinct`.

**Seed fixes, review sweep: e2e** (MVP+, fix release)  ✅ shipped in v0.12.43 (no ranking change)

Archived: `openspec/changes/archive/2026-10-31-e2e-seed-review-fixes/`. Spec: delta to
`web-client` ("End-to-end coverage of the main flows"). `Bug_Backlog.md` batch 30 (SEED-1…SEED-19;
SEED-13, SEED-14, SEED-18 accepted). `/security-review` of `e2e/`: nothing.
- `e2e_seed`: `refuse_unless_e2e(installed_apps, database)` (app and `E2E_DATABASE`
  `contribfinder_e2e`) before any side effect; `seed(attempts) -> {user: id | [id per attempt]}`
  (`READ_USERS`, `UNSYNCED_USER` one id; `MUTATING_USERS` `e2e-save`, `e2e-dismiss`,
  `e2e-delete`, copies `<user>-retry<n>`, never `~`: `staleness.RELEASED_MARK`). `_reset` also
  clears sessions and audit entries.
- `playwright.config.ts` `RETRIES` → `scripts/e2e-backend.mjs <sessions> <attempts>` →
  `--attempts`. `fixtures.ts` `signInAs` reads the sessions file once: a string serves every
  attempt, a list is indexed by `testInfo.retry` (missing → error naming the attempt). A new
  data-changing spec adds its user to `MUTATING_USERS` and `SeededUser`.
- `services.jobs.new_job(user, job_type)` builds a PENDING job (no checks; `_start_job` uses
  it). `e2e.builders.make_issue -> Issue`; `add_candidate` keeps the candidate's times within its
  records'.

**Service fixes, review sweep: services** (MVP+, fix release)  ✅ shipped in v0.12.44 (no ranking change)

Archived: `openspec/changes/archive/2026-10-31-services-review-fixes/`. Specs: deltas to
`recommendation-engine` ("Recommendation generation job"), `sync-jobs` ("Data versions
endpoint"). `Bug_Backlog.md` batch 31 (SVC-1…SVC-20; SVC-16 open, accepted rows listed there).
`/security-review` of `services/*.py`: nothing.
- `data_deletion.delete_github_data` captures `user_id` first (account deletion deletes the user
  before commit); purges on commit and queues `github.purge_user_cache(user_id)` with
  `countdown=SYNC_STALE_AFTER_SECONDS` (robust). Root fix still open: SVC-16 (per-user ETag
  cache generation).
- `_delete_orphans` locks the touched repositories in GitHub ID order (every bulk repository lock
  uses it), then deletes and counts from `delete()`.
- `run_tracked_job(..., on_failed=)` runs after a final failure (never a retry or cancel), through
  `_follow_up` like `on_completed`; generation passes `rerun_recommendations_if_requested` to
  both. `_end_jobs` locks `order_by("pk")`; `claim_job` returns None for a job gone after the claim.
- `services/feedback._current(recommendation, lock=)` re-reads what an event snapshots;
  `opened_issue` locks its issue after the recommendation (gone → no event).
- `data_versions`: `recommendations` also takes the latest `feedback.LIST_ACTIONS` event
  (saved, unsaved, dismissed, undismissed); partial index `feedback_list_change_idx`
  (`feedback.0006`). Four reads.

**GitHub service fixes, review sweep: services/github** (MVP+, fix release)  ✅ shipped in v0.12.45 (no ranking change)

Archived: `openspec/changes/archive/2026-11-02-github-services-review-fixes/`. Spec: delta to
`github-data-sync` ("Credential use during sync", "External contribution ingestion").
`Bug_Backlog.md` batch 32 (GHS-1…GHS-10). Fix-diff review of 0.12.45–0.12.47: one `/simplify`
and one `/code-review` over the combined diff, batch 35 (FD-1…FD-10), archived as
`2026-11-02-fix-diff-review-fixes` (delta to `github-authentication` "Disconnect GitHub").
- The repositories step chooses by push time and upserts in GitHub ID order (the bulk lock
  order). Callers of `storage.replace_languages`/`replace_dependencies` hold the repository
  row lock: the sync's languages and dependencies steps call `storage.lock_repository(repo)`
  inside `job_write`; `upsert_repository` and the analysis' claim already hold it.
- `client._api_origin(url)` (scheme, host, port of `GITHUB_API_BASE_URL`) is the one origin check
  (redirects, `_link(header, rel)` for `next` and `last`). `_send` maps `httpx.InvalidURL` to
  `GitHubClientError` and any other `httpx.HTTPError` to `GitHubTransientError`; httpx raises
  `RemoteProtocolError` (transient) for a malformed Location itself.
- `services/github/errors.py` holds `API_VERSION`, the secondary-limit constants and
  `error_for_response(response, path)` (the one status → error mapping). `oauth._revoke` passes a
  403/429 to it and raises a `GitHubRateLimited` (retried by `revoke_later`); `client` and
  `oauth` both import from `errors`, never from each other's privates. `revoke_later` retries a
  rate limit after `min(wait, GITHUB_MAX_RETRY_DELAY)` (FD-1); the shared policy would fail it.
  Test helper `test_github_sync.running_sync_job(user)` builds a RUNNING sync job.
- `GITHUB_ETAG_MAX_BYTES` (256 KiB, `core.E020`): larger 200 bodies are not cached.
- Contributions: `_merge_by_repository` sums plan items per stored pk; `_store_contributed_repository`
  returns None for 404 or now-owned and lets other `SKIPPABLE` errors through, recorded in
  `contrib_skipped` (links kept by `full_name__iexact`). Dependencies: `dependencies_ids` frozen
  on the first attempt. `client.parse_dt` is the one GitHub time parser (`sync` uses it).

**API client fixes, review sweep: frontend/src/api** (MVP+, fix release)  ✅ shipped in v0.12.46 (no ranking change)

Archived: `openspec/changes/archive/2026-11-02-api-client-review-fixes/`. Spec: delta to
`web-client` ("Retry policy", new "Request failures"). `Bug_Backlog.md` batch 33 (API-1…API-5,
API-9 fixed; API-6, API-7 accepted; API-8 false positive). Fix-diff review: batch 35 (see
0.12.45).
- `apiFetch` throws only `ApiError`: `send()` wraps a fetch rejection as `ApiError(0,
  'network_error')` (an `AbortError` passes through for TanStack Query), a 2xx body that is not
  JSON is `ApiError(status, 'invalid_response')`; the non-envelope error keeps `retryAfter`.
- `isRetryable` (`src/app/queryClient.ts`): only `ApiError` with status 0 or 5xx.
- `ensureCsrfToken({ keepalive })` shares one module-level `pendingCsrf`; a non-ok `/auth/csrf/`
  raises `toApiError`; `csrf_unavailable` only when an ok answer set no cookie. `apiFetch`
  forwards `init.keepalive`.
- `ApiInit` = `RequestInit` with `json` (exclusive with `body`): sets `Content-Type` and
  `JSON.stringify`. New JSON callers use it, never a hand-built header.

**Sign-in and sign-out fixes, review sweep: frontend/src/features/auth** (MVP+, fix release)  ✅ shipped in v0.12.47 (no ranking change)

Archived: `openspec/changes/archive/2026-11-02-auth-review-fixes/`. Spec: delta to `web-client`
("Ended session returns to sign-in", new "Leaving the signed-in app"). `Bug_Backlog.md` batch 34
(AUTH-1…AUTH-9). Fix-diff review: batch 35 (see 0.12.45).
- `authErrorMessage` reads own keys only (`Object.hasOwn`).
- `RequireAuth` renders the `Outlet` whenever `me.data` exists. The query cache runs
  `endSession` on a 401 from `/auth/me` only when that query held data (a first visit stays
  silent).
- `src/app/session.ts` holds the session primitives: `meQueryKey`, `ENDS_SESSION_META_KEY`,
  `Navigate`, `isMe`, `endSession` and `leaveSignedIn` (one `leave` core: cancel, remove the
  identity, navigate; `leaveSignedIn` then `clearSignedInData`). `queryClient.ts` and
  `features/auth/api.ts` (which re-exports `meQueryKey`, `ENDS_SESSION_META_KEY`) import it, never
  each other. Log out, disconnect and delete account
  (`useSignOutMutation`) call it from the hook's `onSuccess`; components call `mutate()` with no
  callbacks. Delete GitHub data cancels `['profile']`/`['jobs']`, awaits the identity and
  `['sync']` refetch, navigates to `/onboarding` from the hook, then removes them.
- `accountMutationKey = ['account']` prefixes the four account mutations;
  `useAccountActionPending()` disables every account button (sections and Log out). A new
  account action uses the key.

**Job fixes, review sweep: jobs** (MVP+, fix release)  ✅ shipped in v0.12.48 (no ranking change)

Archived: `openspec/changes/archive/2026-11-02-jobs-review-fixes/`. Specs: deltas to `sync-jobs`
(new "Stalled jobs are reported"), `web-client` (new "Stalled job"). `Bug_Backlog.md` batch 36
(JOB-1…JOB-10; JOB-9, JOB-10 accepted, JOB-8 partial). One `/simplify` over the combined 0.12.48–0.12.50 diff (batch 39); the fix-diff
`/code-review` was skipped (owner).
`/security-review` of `jobs/`: nothing.
- `job_guard.is_stalled(job, now)`: RUNNING with `updated_at < stale_before(now)`;
  `services.jobs._stale_running` is its query form (a test checks they agree). `SyncJobSerializer`
  exposes it as `stalled` on every returned job (sync, discovery, generation status, start).
  Reading never changes the job.
- SPA: `isStalled(job)` (`src/app/jobTransitions.ts`) is active and stalled. `isActive` stays
  true for a stalled job (polling continues, no finished-job refresh); `usePipelineStage`
  returns `'stalled'` when the first active job of the chain is stalled; AppShell's Refresh and
  onboarding's Try again work over a stalled sync (the start fails it `worker_lost`). Test job
  fixtures carry `stalled: false`.
- `jobs.models.JobStatus` (module level; `SyncJob.Status` is the same class) and
  `ACTIVE_STATUSES`: the one active list, also for the unique constraint and the partial index
  `syncjob_active_updated_idx` (`jobs.0007`). `SyncJob.is_active` removed.
- `SyncJobAdmin(core.admin.ViewOnlyAdmin)` (view only: a save would overwrite a worker's claim
  and bump the heartbeat); `list_select_related`. Beat `recover-stale-jobs` has
  `options.expires = JOB_RECOVERY_INTERVAL_SECONDS`.

**Developer profile fixes, review sweep: developers** (MVP+, fix release)  ✅ shipped in v0.12.49 (no ranking change)

Archived: `openspec/changes/archive/2026-11-02-developers-review-fixes/` (no spec change,
`skip_specs`). `Bug_Backlog.md` batch 37 (DEV-1…DEV-9; DEV-6 accepted with a guard test).
One `/simplify` over the combined 0.12.48–0.12.50 diff (batch 39); the fix-diff
`/code-review` was skipped (owner). `/security-review` of
`developers/`: nothing.
- The developer admins use `core.admin.ViewOnlyAdmin` (no add, change or delete): developer
  data and catalog rows are removed only by `data_deletion`. `list_select_related` per admin;
  `InterestEvidenceInline`.
- `developers.models.EVIDENCE_ORDER` (source, `observed_at` desc nulls last, pk): model ordering
  and both API prefetches. Skill and interest lists end with `pk` (`developers.0002`, state only).
- `reanalyze_profiles`: active users only; a user with an active sync (`active_jobs`, so not a
  stalled one) is skipped and counted `syncing`.
- `tests/test_developers_review_fixes.py` fails once `SKILLS` or `INTERESTS` exceeds
  `ProfileListPagination.max_page_size` (200): the SPA (`features/profile/api.ts`) reads one page.

**Repository data fixes, review sweep: repositories** (MVP+, fix release)  ✅ shipped in v0.12.50 (no ranking change)

Archived: `openspec/changes/archive/2026-11-02-repositories-review-fixes/`. Spec: delta to
`repository-analysis` ("Background refresh"). `Bug_Backlog.md` batch 38 (REPO-1…REPO-8; REPO-8
accepted). One `/simplify` over the combined 0.12.48–0.12.50 diff (batch 39); the fix-diff
`/code-review` was skipped (owner). `/security-review`
of `repositories/`: nothing.
- Every repository admin uses `core.admin.ViewOnlyAdmin` (`NoAddDeleteAdmin` plus no change);
  inlines `can_delete = False`, `list_select_related` per list.
- `_refresh` (`repositories/tasks.py`) decides through `attempt_number(..., eager=)`;
  `internal_error` is logged with `logger.exception`. Database errors are still not retried
  (shared policy); the refresh failure delay retries them.
- `backlog.mark_queued(pks, now)` (a scheduled retry renews `refresh_queued_at`) and
  `backlog.unmark_queued(pks)` (a send the broker refused); `process_repository_backlog` tries
  every send and returns the number sent.
- Viewing a repository in the admin raises Django's `RemovedInDjango60Warning` (URLField scheme);
  `FORMS_URLFIELD_ASSUME_HTTPS` is not set yet.
- `/simplify` (batch 39): `core.admin.ViewOnlyAdmin` (`NoAddDeleteAdmin` plus no change) is the
  one view-only base; a new admin for job-written data uses it. `recommendations/admin.py`'s own
  `ReadOnlyAdmin` (allowed delete, SIM-8) was removed in 0.12.52. Admin tests use `shared_fixtures.assert_view_only(model, user, obj)` and
  `changelist_queries(client, url)` with pytest-django's `admin_user`/`admin_client`. SPA:
  `features/sync/messages.STALLED_NOTICE`; `isStalled` reads `job.stalled` only.

**Issue data fixes, review sweep: issues** (MVP+, fix release)  ✅ shipped in v0.12.51 (no ranking change)

Archived: `openspec/changes/archive/2026-11-03-issues-review-fixes/` (no spec change,
`skip_specs`). `Bug_Backlog.md` batch 40 (ISS-1…ISS-8; ISS-3, ISS-4, ISS-6 accepted).
`/simplify` and the fix-diff `/code-review` were skipped (owner). `/security-review` of
`issues/`: nothing.
- `IssueAdmin` and `RecommendedIssueAdmin` use `core.admin.ViewOnlyAdmin` (deleting an issue
  cascaded into recommended issues and left the recommendation's issue snapshots stale);
  `IssueAdmin.list_select_related = ("repository",)`. SIM-8 closed in 0.12.52.
- `IssueTechnologySerializer.source` choices are `technologies.TITLE`, `LABEL`, `BODY`.
- Detail staleness (current skills for "matched", an issue assigned, locked or transferred
  since generation) is bounded by the freshness sweep; design D3 rejects a detail-only filter
  (the recommendation would still link an issue that 404s).

**Recommendation fixes, review sweep: recommendations** (MVP+, fix release)  ✅ shipped in v0.12.52 (no ranking change)

Archived: `openspec/changes/archive/2026-11-03-recommendations-review-fixes/` (no spec change,
`skip_specs`). `Bug_Backlog.md` batch 41 (REC-1…REC-10; REC-5 false positive) and SIM-8.
`/simplify` and the fix-diff `/code-review` were skipped (owner). `/security-review` of
`recommendations/`: nothing.
- `recommendations.admin.ReadOnlyAdmin` is gone: `RecommendationAdmin` and the feedback admins
  use `core.admin.ViewOnlyAdmin` (reason inline `can_delete = False`, `list_select_related`
  each). `ScoringConfigAdmin` is `NoAddDeleteAdmin`: configurations come from seed migrations;
  its changelist has no actions. Every admin now uses a `core.admin` base.
- `ScoringConfig.save` raises `ImmutableConfig` when the row is gone (no re-insert).
- `evaluate_ranking --top-n` below 1 → `CommandError`. `--write-baseline --top-n` is specified
  behavior (REC-5).
- `services/evaluation/sheet.py`: `_single_developer` and `_candidate_names` raise `SheetError`
  for a malformed export; `candidate_count(export)`; `import_sheet` validates before unpacking.
- `readme_excerpt`: `html.unescape` after `plain_text`; `_` stripped at word edges, `~` only as
  `~~`; cut at `limit + 1`. Status endpoint: last time from the latest row (3 queries).

**Feedback fixes, review sweep: feedback** (MVP+, fix release)  ✅ shipped in v0.12.53 (no ranking change)

Archived: `openspec/changes/archive/2026-11-03-feedback-review-fixes/` (`skip_specs`; spec
"Recording feedback" edited directly for FD2-6). `Bug_Backlog.md` batch 42 (FB-1, FB-3, FB-5
fixed; FB-2, FB-6 accepted by the owner; FB-4 false positive, FB-7 wontfix). One `/simplify` and
one fix-diff `/code-review` over the combined 0.12.51–0.12.54 code: batch 50 (FD2-1…FD2-9), fixed
before commit. `/security-review` of `feedback/`: nothing.
- `services.feedback.record(user, recommendation, action, *, issue_id=None)`: after
  `_current(lock=True)` one locking query (`select_for_update(of=("self",))` on the issue joined
  to this recommendation's relevant issues). A miss is a race (closed, or dropped by a
  regeneration): no event, `False`, 204, like a recommendation gone; only an issue of another
  repository raises `IssueNotRelevant` (400 `issue_id`). Views never read `RecommendedIssue`.
- `feedback.api._own_recommendation` loads `only("pk", "repository_id")`; services re-read what
  they snapshot. `_current_recommendation(user, repository_id)` also loads the repository, so
  `dismiss` reads once; a repository deleted meanwhile raises `Recommendation.DoesNotExist` → 404.
  A service called from a view must not touch `recommendation.repository` before its re-read.
- SPA: `useSave`/`useUnsave` take `{ id, repositoryId }`; every unsave goes through
  `unsaveRepository` (`DELETE /saved/{repositoryId}`, works after the recommendation is
  regenerated away). `DELETE /recommendations/{id}/save` is kept for API clients only.

**Profiling fixes, review sweep: services/profiling** (MVP+, fix release)  ✅ shipped in v0.12.54 (no ranking change)

Archived: `openspec/changes/archive/2026-11-03-profiling-review-fixes/`. Spec: delta to
`skill-detection` ("README skill evidence", "Dependency evidence", "Contribution evidence");
after the fix-diff review "README skill evidence" and `developer-profile` "Experience level"
were edited directly. `Bug_Backlog.md` batch 43 (PROF-1…PROF-9 fixed; PROF-8 owner decision:
forks never count) and batch 50. `/security-review` of `services/profiling/`: nothing.
`TAXONOMY_VERSION` 2026.11.1; baselines unchanged.
- `ProfileInput.__post_init__` normalizes once for every consumer: `readme` without HTML
  comments, `contributions` without forked repositories (evidence, interests and experience).
  Tests build inputs through `profiling_fixtures.profile(...)` and read `.readme` from it.
- `services.profiling.text.strip_html_comments` (`<!--.*?(?:-->|\Z)`, an unterminated comment
  hides the rest) is the one stripper: `ProfileInput`, `parse_pom`, issue difficulty (`classify`).
- `PhraseMatcher` keys and looks up by `casefold()` and skips a miss: it never raises, whatever
  the text (also used on repository descriptions and issue text).
- `tech_sections` follows CommonMark fences (a run of 3+ backticks or tildes; closed only by the
  same character, at least as long, nothing after it); lines inside are section text, never
  headings. `_ATX` closes only on whitespace + `#`.
- Manifests: `_pep508_names` takes only a list, `_table(value)` for TOML tables; `_PEP508_DIRECT`
  (`name[extras] @ URL`) before the URL skip; `_strip_gradle_comments` matches string literals or
  comments and puts strings back (globs and URLs survive).
- Catalog: one `_sync_catalog(model, catalog, slugs, fields)` in slug order: `in_bulk`, insert
  only missing slugs (`ignore_conflicts`), `bulk_update` rows whose fields differ. An unchanged
  taxonomy costs one read and writes nothing.
- Tests: `make_recommendation` (from `test_models_phase5`), `shared_fixtures.assert_changelist_flat`;
  strings with look-alike letters use `chr()` code points (ruff RUF001).

**Query client fixes, review sweep: frontend/src/app** (MVP+, fix release)  ✅ shipped in v0.12.55 (no ranking change)

Archived: `openspec/changes/archive/2026-11-03-app-review-fixes/`. Spec: delta to `web-client`
("Refresh derived data on job transitions", "Ended session returns to sign-in"). `Bug_Backlog.md`
batch 44 (APP-1…APP-6, APP-9, APP-10 fixed; APP-7, APP-8 accepted). `/simplify` and the fix-diff
`/code-review` were skipped (owner). `/security-review` of `src/app/`: nothing.
- `fetchStatusAndRefresh<S>(queryClient, key, path, signal, refresh)` fetches `path` itself with
  the `queryFn`'s `signal`; an aborted fetch never compares, and a status without a job never
  refreshes. A new status hook passes its path and signal (since the `/simplify` below).
- `useStartSync` awaits `cancelQueries(syncStatusKey)` before `setQueryData`; a new mutation that
  writes a status key must cancel it first.
- `createQueryClient`: a sign-out mutation that fails (not with a 401) refetches `/auth/me`, so a
  session that ended while it was pending ends through the identity's 401; a rejected
  `endSession` resets `signedOut` and puts the cached identity back (CR-7). One flag, `signedOut`.
- `useDataVersions` invalidates once with a `partialMatchKey` predicate. `dataVersions.test.ts`
  scans `src/` (`import.meta.glob` `?raw`) and fails when a `['profile', '<name>'` key is in no
  `AREA_KEYS` area.

**Route fixes, review sweep: frontend/src/routes** (MVP+, fix release)  ✅ shipped in v0.12.56 (no ranking change)

Archived: `openspec/changes/archive/2026-11-03-routes-review-fixes/`. Spec: delta to `web-client`
("Refresh derived data by data versions"; new "Failed refresh keeps the page", "Sync start
errors", "Sign-in page while the identity loads"). `Bug_Backlog.md` batch 45 (ROUTE-1…ROUTE-10;
ROUTE-10 in part, no not-found page). `/simplify` and the fix-diff `/code-review` were skipped
(owner). `/security-review` of `routes/`: nothing.
- Pages gate on `data`, never `isError`/`isSuccess` first: a failed refetch keeps what is shown;
  a failed first load shows an error line (`src/components/Loaded`), never an empty list. New
  pages follow the same order (pending → no data: error → data).
- `SignedInLayout` refetches the versions when `pathname + search + hash` differs from the
  previous route (a ref), never on state-only navigations.
- `RequireAuth` renders `<Outlet context={me.data} />`, `SignedInLayout` passes it on;
  `useSignedInUser()` (`features/auth/api.ts`, `useOutletContext<Me>()`) reads it in any page
  under them.
- `startErrorText(error, at)` (`features/sync/messages.ts`) is the one sync start error text;
  pass the mutation's `submittedAt`. `formatWait` removed.
- `LandingPage` shows "Loading…" while `me.isPending` (since batch 52; was nothing).

**Issue detail fixes, review sweep: features/issues** (MVP+, fix release)  ✅ shipped in v0.12.57 (no ranking change)

Archived: `openspec/changes/archive/2026-11-03-issue-detail-review-fixes/`. Specs: deltas to
`issue-matching` ("Issue detail page"), `recommendation-feedback` ("Feedback events"),
`web-client` ("Failed refresh keeps the page"). `Bug_Backlog.md` batch 46 (FI-1…FI-3, FI-6,
FI-7, FI-10 fixed; FI-4 guard; FI-5, FI-8, FI-9 false positives). `/simplify` and the fix-diff
`/code-review` were skipped (owner). `/security-review` of `features/issues/`: nothing.
- `src/components/ExternalLink` (`href`, `onOpen`): new tab, `noopener noreferrer`, `onOpen` on
  click and middle-button `auxclick`. Every GitHub link that records feedback uses it.
- `src/components/Fact` (`term`, `value`, optional `note`) and `src/lib/format` (`formatDate`,
  `formatDateTime`, `formatTime`): the one copy each; every external link uses `ExternalLink`.
- `/simplify` over the combined 0.12.55–0.12.57 diff (4 agents, one diff; batch 51 of
  `Bug_Backlog.md`): helpers above, `useDataVersions()` without `enabled`, lazy source glob in
  `dataVersions.test.ts`. Skipped: a shared page-state helper for pages outside the diff
  (`RecommendationDetailPage`, `DiscoveryCard`, `SavedPage`, `RecommendationList` still check
  `isError` first; their low-group sweep), the signal names as an OpenAPI enum (API change).
- `features/issues/evidence.ts` `SIGNAL_TEXT` words each difficulty signal; unknown ones are
  dropped. `tests/test_issue_signal_wording.py` (backend) runs `classify.difficulty` and fails
  when its signals differ from the `SIGNAL_TEXT` keys: a new signal needs words on the page.
- `IssueDetailPage` and `RecommendationDetailPage` end with `DeadEnd` only for a 404 or without
  data (batch 45 page order); `src/components/Loaded` (`query`, `failed`, optional `loading`,
  render-prop children) is the shared form for sections and cards (`AppShell`, `DiscoveryCard`).
  Fix-diff `/code-review` of 0.12.55–0.12.57: batch 52 (CR-1…CR-10), fixed before commit. Refetch
  tests must wait after `refetchQueries` (`settle`): TanStack notifies observers on a timer, so
  an assertion right after `act` sees the old render.

**Browser-test tooling fixes, review sweep: frontend/e2e + config** (MVP+, fix release)  ✅ shipped in v0.12.58 (no ranking change)

Archived: `openspec/changes/archive/2026-11-03-e2e-config-review-fixes/` (no spec change,
`skip_specs`). `Bug_Backlog.md` batch 47 (E2EC-1, E2EC-3, E2EC-4, E2EC-6, E2EC-7 fixed; E2EC-2,
E2EC-5 accepted). `/simplify` and the fix-diff `/code-review` were skipped (owner).
`/security-review`: nothing.
- `e2e/fixtures.ts` `sessionId(user, testInfo)`: a data-changing user throws for
  `testInfo.repeatEachIndex > 0` and, for a retry past the seeded copies, names `RETRIES`. Only
  `RETRIES` in `playwright.config.ts` changes retries; `--repeat-each`, CLI `--retries` and a
  second `--ui` run are unsupported for those tests (README "End-to-end tests").
- `playwright.config.ts` `SERVE` carries `--host localhost` for both servers.
- `vite.config.ts` imports `configDefaults` from `vitest/config` (no triple-slash reference);
  `test.exclude` is `[...configDefaults.exclude, 'e2e/**', 'dist-e2e/**']`.
- `policy.spec.ts`: every taken violation must name the `img-src` directive.

**Runner script fixes, review sweep: scripts** (MVP+, fix release)  ✅ shipped in v0.12.59 (no ranking change)

Archived: `openspec/changes/archive/2026-11-03-scripts-review-fixes/`. Spec: delta to
`developer-tooling` ("Stopping the local stack stops only this repository", "Local Redis stays
reachable while the stack runs", "Backend commands find uv without PATH"). `Bug_Backlog.md`
batch 48 (SCR-1…SCR-4, SCR-6…SCR-10 fixed; SCR-5 accepted). `/simplify` and the fix-diff
`/code-review` were skipped (owner). `/security-review` of `scripts/`: nothing.
- `stack.matchStack(processes, records, repo, selfPid) -> { kill, remove, unknown }`: `repo` any
  case and separator (normalized once, trailing `/`, so a sibling folder never matches); a live
  record with `cmd: null` and the recorded executable goes to `unknown` (kept, not killed).
  Path matching needs the stack's program shape: `VITE` (`/node_modules/vite/bin/vite.js`),
  Celery as the program (`isCelery`, since 0.12.60), `RUNSERVER`. A new stack program that
  must be found by path needs a shape there and a test.
- `stop.mjs` lists every Windows process (`CommandLine` may be null) and reports unknowns.
- `runChild`: `grouped = posix && (options.detached ?? true)`; a non-grouped child gets the
  stop signal itself (the force kill takes the tree, since 0.12.60).
- `redis.mjs`: `stop(code = 0)`; `stop(1)` when Redis never answers or the keep-alive fails
  (`'error'`, or restarts used up).
- `env.redisTarget` strips IPv6 brackets; `uv.newestPythonFirst(names)` orders install folders.
  Every script takes `root` from `env.mjs`.
- Shell heredocs in Claude Code's Bash on this machine turn a double backslash into a single one:
  write files with backslashes through the Edit/Write tools, never a heredoc.

**CI fixes, review sweep: .github/workflows** (MVP+, fix release)  ✅ shipped in v0.12.60 (no ranking change)

Archived: `openspec/changes/archive/2026-11-06-ci-review-fixes/`. Spec: delta to
`developer-tooling` (new "CI installs the committed locks", "CI runs pinned third-party code
without a stored token", "Runner tests run on Windows and Linux", "Browser test reports survive a
timeout"). `Bug_Backlog.md` batch 49 (CI-1…CI-10), closing the medium group of the sweep.
One `/simplify` (batch 53) and one fix-diff `/code-review` (batch 54, CR3-1…CR3-8, all fixed)
over the combined 0.12.58–0.12.60 code. `/security-review`: nothing.
- POSIX `killTree(pids)` (`child.mjs`): lists `ps -eo pid=,ppid=` first, then SIGKILLs each
  group a pid leads and every descendant (`withDescendants(roots, pairs)`, pure); `runChild`'s
  force kill is always `killTree(child.pid)`. Celery is matched by `stack.isCelery(line)`: the
  command (`.../celery`, `celery.exe`) or what python runs (`.../celery`, `-m celery`, past
  interpreter flags), never an argument. `policyViolations.take()` also ignores later entries
  with a taken text. A second `--ui` run is undetectable (documented, not guarded).
- `uv sync --locked` in every job and `UV_LOCKED: "1"` at workflow level (covers `uv run` in npm
  scripts): a `pyproject.toml` change without `uv lock` fails CI. `audit.yml` keeps
  `uv export --frozen` (reads the lock only).
- Frontend job: Lint, Format, Build, Tests (no Type check step; `csp.config.test.ts` sees
  `dist/index.html`). Drift: `git status --porcelain -- apps/frontend/src/api` must be empty.
- `gen:api` runs `tools/api-types/node_modules/openapi-typescript/bin/cli.js`; `api-contract`
  runs `npm ci` there. A new dependency there needs the owner's `npm install --allow-remote=all`.
- Every `uses:` is `owner/action@<40-hex sha> # vX.Y.Z` (newest tag of the major in use, from
  `git ls-remote --tags`, annotated tags peeled); every checkout `persist-credentials: false`.
  A new action or step follows both.
- Browser tests: step `timeout-minutes: 20`; `playwright-report/` and `test-results/` upload
  `if: failure() || cancelled()`. Browser cache key: `hashFiles` of the installed
  `@playwright/test/package.json`. `csp.config.test.ts` runs the built-index test whenever `CI`
  is set (a missing build fails).
- Job `scripts-windows` (`windows-latest`): `npm run test:scripts`, no install (script tests
  import only Node built-ins and `./*.mjs`; keep it so). Lint and format stay on Linux.
- `scripts/env.mjs` `NPM_TREES` (root, `apps/frontend`, `apps/frontend/tools/api-types`) is the
  one list for `setup.mjs` and `audit.mjs`; `env.test.mjs` fails when a tree lacks a lockfile or
  `ci.yml` entry, or a `tools/*` lockfile is unlisted. A new npm tree goes there and in `ci.yml`.
- Task 5.4 closed: CI (`scripts-windows` included) green on `main` after the push. No carry-overs.

**Public-release preparation** (MVP+, docs)  ✅ shipped in v0.12.61 (no ranking change)

No OpenSpec change (documentation and repository hygiene). `Bug_Backlog.md` batch 55
(PUB-1 fixed, PUB-2 accepted, PUB-3 open), `ideas.md` §5.
- `CONTRIBUTING.md` (setup, where code goes, checks, dependency and pull request rules); keep it
  in step with §3, §5 and §6. Linked from the README.
- `CHANGELOG.md` has no compare link references: the repository has no `v*` tags. Tag release
  commits first if the links come back.
- `.gitignore` also ignores `*.pem`, `*.key`, `*.p12`, `*.pfx` and `.envrc`.
- Open (owner only, PUB-3): private vulnerability reporting, secret scanning with push
  protection, Dependabot alerts, `main` protection, approval for fork workflows, then flip to
  public (hard to undo: clones and forks persist).

**Repository service fixes, review sweep: services/repositories** (MVP+, fix release)  ✅ shipped in v0.12.62 (ranking-visible through data)

Archived: `openspec/changes/archive/2026-11-12-services-repositories-review-fixes/`. Specs: deltas
to `github-data-sync` (new "Stored GitHub text"; "Profile README ingestion"), `repository-analysis`
("Repository data collection"; new "Identity confirmed before a refresh without metadata",
"Repository names compare case-insensitively", "Broker refusal while queuing a released name"),
`repository-discovery` (new "Eligibility re-check stamped when made"). `Bug_Backlog.md` batch 56
(RS-1…RS-10; RS-4 false positive), the first module of the low group. One `/simplify` and one fix-diff
`/code-review` over the combined 0.12.62–0.12.63 code (batch 58, see 0.12.63). `/security-review`: nothing.
- `services/github/client.storable(text)` (NUL removed, unpaired surrogates → U+FFFD) is the one
  cleaner: `_Response.json()` walks every string (keys included), `_Response.content` serves raw
  files (`get_readme`, `get_profile_readme`, `get_file`). The ETag cache keeps the raw body. A new
  raw-file reader uses `.content`, never `.text`.
- Analysis `_fetch`: a refresh without metadata calls `_identity` (by name, conditional)
  first; another GitHub ID or a 404 adds the metadata part (by ID). `fetched_name` is decided
  after the fetch. Tests of partial refreshes register `repo_fixtures.same_repository(router,
  name, id)`; request-count assertions include that check.
- `lifecycle.fail` returns whether it changed the row (`run` → SKIPPED when not);
  `release_name` matches `full_name__iexact` and locks holders `order_by("github_id")` first,
  served by `repository_full_name_upper_idx` (`repositories.0010`); `recheck_eligibility` stamps
  transitions with `timezone.now()`.
- `queue_released`: `on_commit(send, robust=True)`, refused sends `unmark_queued`.
- Entry-label flags come from `services.issues.labels.category`; `normalize_label` is gone.
  Benchmarks store the flags, so baselines did not move. `mark_stale` uses `.only(...)` and
  grouped updates.

**Issue analysis fixes, review sweep: services/issues** (MVP+, fix release)  ✅ shipped in v0.12.63 (ranking-visible through data)

Archived: `openspec/changes/archive/2026-11-12-services-issues-review-fixes/`. Specs: deltas to
`issue-analysis` ("Label normalization", "Difficulty estimate", "Issue technologies"),
`issue-ingestion` ("Issue collection"). `Bug_Backlog.md` batch 57 (ISV-1…ISV-10; ISV-3 in part,
ISV-9 accepted). One `/simplify` and one fix-diff `/code-review` over the combined
0.12.62–0.12.63 code: batch 58 (CR4-1…CR4-10), fixed before commit. `/security-review`: nothing. `ISSUE_TAXONOMY_VERSION` 2026.11.1; baselines unchanged.
- `labels.parts(name) -> LabelParts(full, scope, value)` (`lru_cache`) is the one label parser:
  a punctuated scope (`type:`, `kind/`, `[type]`), else leading words in `labels.SCOPE_WORDS`
  (`type-bug` → `bug`, `E-easy` → `easy`). `forms` and `category` read it. A test fails when an
  alias or difficulty form starts with a scope word: a new scope word must not clash.
- Difficulty votes: unscoped labels, or a scope in `labels.DIFFICULTY_SCOPES` (a subset of
  `SCOPE_WORDS`, so `skill-easy` parses too); the
  good-first-issue category votes beginner under any scope. Length after
  `strip_code_fences(strip_html_comments(body))`.
- `services/profiling/text.py` holds the one CommonMark fence rule (`FENCE`, `closes_fence`,
  `strip_code_fences`); `readme.tech_sections` uses it.
- Label technologies: `ALL_MATCHER` on the value (never the scope), `PLAIN_MATCHER` on the full
  form; body technologies after `strip_html_comments`. `spring cleaning`/`good to go` still match
  (the catalog marks `react` ambiguous too).
- `IssueInput(..., max_chars=)` strips HTML comments, then caps, once for every consumer and the
  stored body; `classify.difficulty` and `technologies.detect` read it as given (a test fails if
  anything else in `services/` calls them). `backlog.send_refreshes(sends)` is the one
  send-and-unmark loop (backlog task, released names).
- `services/github/text.py` (`storable`, `storable_json`, `parse_json`; the JSON walk only when
  the body holds a `\u0000` or lone-surrogate escape) serves the client and `oauth.fetch_identity`.
- `labels.parts`: unpunctuated scope = run of leading `SCOPE_WORDS` (`DIFFICULTY_SCOPES` inside
  it); a lone letter scopes only a known category or difficulty (`C-API` unscoped); `.` kept at
  the start. `labels.scoped_by(scope, words)` decides difficulty votes and whether a scope can
  be a technology (`Rust: async`). `text.FENCE`: a backtick run with a later backtick is no fence.
- `analysis._identity` returns the lookup: a rename is stored as metadata, another ID or 404
  goes to the ID lookup. `storage.lock_for_upsert(repos)` locks rows and name holders in GitHub
  ID order; a batch of upserts calls it first. Tests: `repo_fixtures.take_name`.
- The stored issue body is `strip_html_comments(body)[:ISSUE_BODY_MAX_CHARS]`. core.E040 refuses
  `several_technologies >= many_technologies` and `long_body >= ISSUE_BODY_MAX_CHARS`.
- `contribution_type_evidence` always carries `taxonomy`.

**Discovery fixes, review sweep: services/discovery** (MVP+, fix release)  ✅ shipped in v0.12.64 (ranking-visible through data)

Archived: `openspec/changes/archive/2026-11-14-services-discovery-review-fixes/`. Spec: delta to
`repository-discovery` ("Search queries from the developer profile", "Discovery provenance",
"Discovery yield report"). `Bug_Backlog.md` batch 59 (DSC-1, DSC-2, DSC-4…DSC-8 fixed; DSC-3
false positive). One `/simplify` (`Bug_Backlog.md` batch 61, SIM4-1…SIM4-8) and one fix-diff `/code-review` (batch 62, CR5-1…CR5-8) over the combined 0.12.64–0.12.65 code, fixed before release.
`/security-review`: nothing. Baselines unchanged (benchmarks store candidates).
- `queries.allocate`: leftover slots by largest remainder (`budget * share % total`), ties in
  `STRATEGIES` order, positive shares only; carry and wrap unchanged.
- `plan_queries` maps each skill/interest query key to its topic (`searched_topic`) and
  allocates until the covered topics are the planned ones (starts with all covered; the set
  only shrinks, CR5-1).
- `DiscoveryService._search_started() -> datetime | None` (`search_started_at`) is the one
  "seen this run" boundary: pruning returns 0 without it; `_record` reads the cached
  `_seen_since` (else `self.now`), so a retry or later run is a new service in tests.
- `filters.stored_result_not_code(result, repo, cfg)` (`suspected_list`, then
  `stored_not_code`) is the search step's not-code check (dependencies read only for a
  suspected list); `prefilter` returns before reading stored
  dependencies when another rule rejected.
- `yield_report.load` returns `Run(query_yield, first_finished)` from three JSON key transforms
  (`query_yield`, `queries_done[0]`, `queries_skipped[0]`), window on
  `Coalesce(started_at, created_at)`. A run searched when a query finished (CR5-4):
  `runs_without_search` apart from `runs_without_yield`. Tests build inputs with
  `searched(yields)`.

**Matching fixes, review sweep: services/matching** (MVP+, fix release)  ✅ shipped in v0.12.65 (ranking-visible through data)

Archived: `openspec/changes/archive/2026-11-14-services-matching-review-fixes/`. Specs: deltas to
`repository-activity` ("Activity label"), `recommendation-engine` ("Relevance signals"),
`recommendation-explanations` ("Reasons from scoring evidence"). `Bug_Backlog.md` batch 60
(MAT-1…MAT-5, MAT-7, MAT-8 fixed; MAT-6 rejected by design). One `/simplify` (`Bug_Backlog.md` batch 61, SIM4-1…SIM4-8) and one fix-diff `/code-review` (batch 62, CR5-1…CR5-8) over the combined 0.12.64–0.12.65 code, fixed before release. `/security-review`: nothing. Baselines unchanged.
- `activity.activity_label`: `_meets(count, threshold)` per count; `recently_active` needs a known count
  meeting its threshold, `moderately_active` accepts an unknown one.
- `activity.current(snapshot_days, captured_at, pushed_at, commits, merged, now, thresholds) ->
  (days, label)`: days from `Repository.pushed_at`, else snapshot days plus whole days since
  capture (`_days_since`, also used by `compute_activity`). `load_candidates(profile, *, include_dismissed=False, now=None)` builds `SnapshotData`
  from it under the current `ACTIVITY_THRESHOLDS`; generation passes its `now` and stores
  `Recommendation.activity_label` from the loaded data. Stored snapshots are never relabeled.
  A test double of `load_candidates` must accept `**kwargs`.
- `features.OWN_REPOSITORY_SOURCES` (language, topic, dependency) is what `repo_count` counts;
  `test_own_repository_sources_read_only_owned_repositories` guards the collectors.
- `skill_match` evidence keeps `weight * confidence > 0`. Guard test
  `test_matching_key_lists_match_configuration_validation` (openness flags, activity labels, tech
  sources vs `ranking/config.py`).
- Every reader shows activity as generation scores it (CR5-2): `features.current_activity(
  snapshot, pushed_at, now)` for the saved list and the detail facts (`now` = `generated_at`
  there); `repositories.queries.with_current_activity(snapshots, now, thresholds)`
  (`current_days`, `current_label`) is its SQL form for the discovery pool (filter and paging
  in SQL); `test_sql_activity_matches_python` keeps the two in step. A fixture storing a label
  must also store data that gives it (`test_discovery_api.snapshot`).
- Test fixture `test_recommendation_generation.ready_repo(label=...)` stores activity data that
  gives its label (`ACTIVITY_DATA`, checked by `test_activity_data_gives_its_label`), since
  labels are recomputed at generation.

**Ranking fixes, review sweep: services/ranking** (MVP+, fix release)  ✅ shipped in v0.12.66

Archived: `openspec/changes/archive/2026-11-14-ranking-review-fixes/`. Specs: deltas to
`recommendation-engine` ("Relevance signals", "Recommendation freshness"),
`recommendation-explanations` ("Reasons from scoring evidence"), `recommendation-evaluation`
("Activating a configuration"). `Bug_Backlog.md` batch 63 (RNK-1…RNK-10 fixed; RNK-10 folded into
RNK-8). Task 5.2 (`/simplify`, fix-diff `/code-review`) marked done by the owner without a
separate run. `/security-review`: nothing. Baselines unchanged; no migration or setting.
- `freshness.due_profiles`: the failure backoff compares the latest finished generation
  (COMPLETED or FAILED, by `completed_at`); `last_config` (last completed generation's
  `metadata.config_version`) different from the active version makes a developer due, also with
  0 recommendations. A job without the key never does; the `outdated_config` recommendation
  check stays for older rows.
- `start_due_generations` catches and logs (user id only) a failing `start_recommendations` and
  continues; the PENDING job is re-sent by recovery. `_start_job` itself is unchanged.
- `activation.activate` re-checks the candidate exists after locking the rows, before any update
  (`ActivationError`, nothing changed or audited).
- `score.Scored.parts` holds the contributions `score_candidate` summed; `explain.reasons(signals,
  parts)` (no params default) keeps a reason only when `round(part, 4) > 0` and it has evidence.
  `weighted_score` is gone; tests use `score_candidate` or `contributions` with explicit params.
- `framework_match` filters `Tech.weight > 0` like `skill_match`; `contribution_openness` evidence
  lists flags with points above 0 (value unchanged). `rank_pool` loads issues only when
  `issue_fit` or `difficulty_fit` weighs above 0, else every candidate gets `NO_MATCH`.

**Evaluation fixes, review sweep: services/evaluation** (MVP+, fix release)  ✅ shipped in v0.12.67

Archived: `openspec/changes/archive/2026-11-14-services-evaluation-review-fixes/`. Specs: delta to
`recommendation-evaluation` ("Dataset validation", "Uncertainty of a comparison", "Feedback
report", "Regression baseline", "Blind judging sheet", "Benchmark with real developers").
`Bug_Backlog.md` batch 64 (EVL-1…EVL-7, EVL-9, EVL-10 fixed; EVL-8 accepted). Task 5.2
(`/simplify`, fix-diff `/code-review`) marked done by the owner without a separate run.
`/security-review`: one candidate (CSV formula cells, 3/10), fixed as hardening (EVL-6).
`baselines.json` byte-identical; no migration or setting.
- `bootstrap.MIN_MARKED_DEVELOPERS = 6`; `Interval.developers`, `too_few`; `marked` is false below
  the minimum. `as_dict` adds `developers`, `too_few`; `evaluate_ranking` prints
  `(too few developers to mark: n < 6)` instead of the `*` legend.
- `baseline.write` writes through `core.reports.write_json` and raises `BaselineError` for a
  dataset name without `<name>.json` next to the baselines file; `evaluate_ranking
  --write-baseline` checks each dataset path resolves to `DATASETS_DIR/<name>.json` before
  evaluating.
- `dataset._issue`: `updated_at` must parse and carry `tzinfo`.
- `sheet._cell` (`FORMULA_STARTS`) on description, languages, topics and activity; the repository
  column stays raw so `import_sheet` matches it (a GitHub full name never starts with those).
  `write_sheet` checks repositories is an object holding every candidate. `build` checks
  repositories is an object and developers a list of objects; `resolved` is an ordered set.
- `feedback_report`: `Event.repository`; `load` orders by `created_at, id` and reads
  `repository_full_name`. `build` keeps per `(user, repository, version)` a stack of attributed
  decisive events; `unsaved`/`undismissed` (`UNDOES`) remove the latest saved/dismissed, also
  without a rank of their own. The outcome is the top of the stack; `BucketRow`/`LabelRow`
  `positive`, `decisive` come from outcomes, `counts` stay raw. Weights are decisive outcomes;
  `ConfigRows.coverage` = shared weight / all weight. `_reasons` lists other stored reasons after
  `REASONS`; label rows list other stored labels after `LABELS`. Test helpers give each event its
  own repository (`repo()`).

**Recommendations view fixes, review sweep: features/recommendations** (MVP+, fix release)  ✅ shipped in v0.12.68

Archived: `openspec/changes/archive/2026-11-14-recommendations-view-review-fixes/`. Specs: deltas
to `recommendations-view` ("Recommendations on the dashboard", "Repository detail page") and
`recommendation-feedback` ("Save and dismiss in the interface"). `Bug_Backlog.md` batch 65
(REC-1…REC-10 fixed). Task 5.2 (`/simplify`, fix-diff `/code-review`) marked done by the owner
without a separate run. `/security-review`: nothing. `npm run e2e` 10/10.
- `RecommendationList`: a URL value outside a select's options is rendered as an extra option;
  `clearFilters` removes `FILTER_KEYS` and `page` (replace), in the form and beside the
  `validation_error` alert. `settling = dismissing || isPlaceholderData || isFetching`: the
  page > 1 recovery and the empty message both wait for it (deviation from design D2, which
  waited on the dismissal only: an optimistic removal on the detail page emptied the cached
  page before its refetch). Results get `aria-busy`/`opacity-60` and Previous/Next are disabled
  while placeholder data shows. The undo state is read from `location.state.dismissed` on mount
  and the entry replaced with `state: null` in an effect; `closeUndo` only clears component
  state.
- `useDismiss.onSettled` invalidates `recommendationListKey` only when it is the last dismissal
  in flight (`isMutating(dismissMutationKey) === 1`), so a refetch never brings back a card
  still being dismissed.
- `features/recommendations/navigation.ts`: `listState(search)` (card links' state, title and
  relevant-issue count) and `listPath(state)` (`/app` plus `from` when it starts with `?`).
  The detail page's Back link and after-dismiss `navigate` use it.
- `messages.ts`: `shareText` (whole percent, `under 1%` below 0.005); `ACTIVITY_TEXT`/`SIZE_TEXT`
  typed with `ActivityLabel`/`RepositorySize` (new in `src/api/types.ts`); `SIZE_OPTIONS` from
  `SIZE_TEXT`; `difficultyText` uses `DIFFICULTY_TEXT.unknown`.
- Tests: `renderRoute(path: InitialEntry)`; navigations from a test go through
  `act(() => router.navigate(...))`; a dismissal test's mock list drops the dismissed card,
  since the list is refetched; the detail page's no-`%` check excludes the language list.
  E2E `dashboard.spec.ts`: Back from a detail page returns to `?page=2`.

**Fix-diff review of 0.12.66–0.12.68** (MVP+, fix release)  ✅ shipped in v0.12.69

No OpenSpec change (as batch 62: the fixes follow the existing specs). `Bug_Backlog.md` batch 71
(CR6-1…CR6-6, all fixed). `/code-review` (high) of the staged 0.12.66–0.12.68 code; three of its
cleanups were already in the unstaged edits. No API, OpenAPI or migration change; baselines
unchanged. Backend 1985 passed, frontend 218 passed; `npm run e2e` not run.
- `feedback_report`: `Stacks` keyed `(user, repository)`; `Decision` gains `version`; an undo
  removes the latest matching decision whatever its version (restore records none, unsave may
  carry a later one); outcomes are the latest decision per version in each stack.
- `useDismiss` (supersedes the 0.12.68 note): a per-query-client count of unanswered dismiss
  requests (`counted` around `mutationFn`) replaces `isMutating(...) === 1`, which two
  overlapping dismissals could both miss.
- `RecommendationList` (supersedes the 0.12.68 `settling`): `settling = dismissing ||
  isPlaceholderData`; the page > 1 recovery also waits for `isFetching`; the empty state shows
  "Loading…" only while settling and not generating.
- `rank_pool`: RNK-9 reverted, issues matched whenever the config has `issues` params (shown,
  not only scored). Archived design D6 of `ranking-review-fixes` left as written.
- `start_due_generations` catches `kombu.exceptions.OperationalError` only.
- `baseline.write` no longer checks dataset files; `check_source` is the one location rule.

**Feedback interface fixes, review sweep: features/feedback** (MVP+, fix release)  ✅ shipped in v0.12.70

Archived: `openspec/changes/archive/2026-11-14-feedback-ui-review-fixes/`. Spec: ADDED "Failed feedback actions" and "Undo notice lifecycle" to
`recommendation-feedback`. `Bug_Backlog.md` batch 66 (FBK-1…FBK-5, FBK-8…FBK-10 fixed; FBK-6, FBK-7
duplicates fixed in 0.12.68). Task 5.2 (`/simplify`, fix-diff `/code-review`) skipped by the
owner. `npm run e2e` 10/10; frontend 232 tests.
- `useSaveToggle`: `setSaved(id, saved)` on error flips only that id back (lists and detail).
  `useDismiss.onMutate` returns `Removed` (per list key: index and item; the detail entry); on
  error each page lacking the id gets the item back at its index (clamped) with `count + 1`.
  `cancelRecommendation` runs both cancels in `Promise.all`.
- `DismissUndo`: keyed by `repositoryId` in `RecommendationList`; `deadline` state (mount + 10 s);
  the timer effect does nothing while `restore.isPending`; `onError` sets `deadline = now + 10 s`.
- `RecommendationDetailPage`: `mounted` ref (true in the effect, false in its cleanup) guards
  `navigate` in `onDismissed`.
- `messages.ts` `FAILED_TEXT`; `RecommendationActions.Failed` (`role="status"`). `SaveButton`
  resets both mutations before a click. Deviation from design D4: `DismissButton` reads the
  latest dismissal's status for its recommendation from `useMutationState` (the card a rollback
  re-inserts is a new component, so `dismiss.isError` would never show). Unsave failure says
  "Couldn't remove." (the spec lists no unsave text). `SavedPage`: `Loaded` for both lists;
  `ShowMore` shows the error while `isFetchNextPageError` and not fetching.
- `features/recommendations/api.ts` exports `recommendationsRootKey`.
- Tests: `later()` (a response answered by the test), `OTHER` card; 14 tests under "failed
  feedback actions" and "undo notice lifecycle".

**Profile page fixes, review sweep: features/profile** (MVP+, fix release)  ✅ shipped in v0.12.71

Archived: `openspec/changes/archive/2026-11-14-profile-ui-review-fixes/`. Spec: delta to `developer-profile` ("Profile page"). `Bug_Backlog.md`
batch 67 (PRF-1…PRF-10 fixed; PRF-2, PRF-4 latent). Task 4.2 (`/simplify`, fix-diff
`/code-review`) skipped by the owner. No e2e run (no spec matches the changed list names);
frontend 238 tests.
- `SkillGroups`: `SkillBar` is `<details className="group">` with a `<summary>` grid (chevron
  `group-open:rotate-90`, name with `title`, bar, label); the evidence list is always rendered
  inside it. Keys `skill.skill.slug`; list names from `CATEGORY_LIST_NAMES`.
- `EvidenceItem.tsx` (label, repository link, detail, observed date) used by `SkillGroups` and
  `InterestList` (keys `interest.slug`, evidence list named "Evidence for <name>").
- `evidence.ts`: `CATEGORY_ORDER = Object.keys(CATEGORY_LABELS)`; `SKILL_SOURCE_LABELS`,
  `INTEREST_SOURCE_LABELS`; `evidenceLabel` falls back to "repository languages" (language
  evidence) or "evidence recorded".
- `languageRows`: sorts a copy by bytes, then name; all rows when at most `MAX_ROWS + 1`.
  `LanguageChart` list named "Languages by code".
- `dataVersions.ts` imports `developerProfileKey`, `skillsKey`, `interestsKey`.
- Tests: the "no number" check reads skill summaries only (evidence details such as "90% of code"
  are in the DOM inside closed disclosures); the expand test uses `findByTitle` and the `open`
  attribute.

**Pipeline progress fixes, review sweep: features/sync + discovery** (MVP+, fix release)  ✅ shipped in v0.12.72

Archived: `openspec/changes/archive/2026-11-15-pipeline-progress-review-fixes/`. Specs: deltas to `sync-jobs` ("Follow-up job
visible with the completion") and `web-client` ("Pipeline progress display"). `Bug_Backlog.md`
batch 68 (PIPE-1…PIPE-10 fixed; PIPE-3, PIPE-8 partial). Task 4.2 (`/simplify`, fix-diff
`/code-review`) skipped by the owner. `npm run e2e` run (onboarding and dashboard progress).
- `services/jobs.py`: `_finish_and_follow_up(job, status, hook, **fields)` wraps `finish_job` and
  `_follow_up` in one `transaction.atomic()`; `_follow_up` runs the hook in a savepoint and logs
  its errors. A broker refusing the follow-up task after commit (`kombu` `OperationalError`) is
  logged; job recovery re-sends the PENDING job. Tests in `tests/test_job_follow_up.py`.
- Deviation from D2: `AppShell` calls `usePipelineStage(!developer.isPending && !developer.data)`,
  not while the profile loads (the cards mount right after and refetch on mount, a second status
  request that broke the transition tests).
- `describeDiscovery` checks stalled before active (`STALLED_NOTICE`); `SyncSteps` reads
  `job.stalled` (running step: `CircleSlash`, "Stopped") and treats unknown states as pending.
- `formatRelative(iso, now)` in `lib/format` (`Intl.RelativeTimeFormat`, future clamped to 0);
  `DiscoveryCard` holds `now`, updated every 60 s while it shows a time.
- `GITHUB_FAILURES` in `features/sync/messages.ts` (reason, `needsSignIn`); sync and discovery add
  their own next step; onboarding takes `needsSignIn` from the failed job or `start.error.code`.

**Shared component fixes, review sweep: components + lib** (MVP+, fix release)  ✅ shipped in v0.12.73

Archived: `openspec/changes/archive/2026-11-15-shared-components-review-fixes/`. Spec: delta to `web-client` ("Render failures
and dead ends"). `Bug_Backlog.md` batch 69 (CMP-1…CMP-10: fixed; CMP-1 partial, CMP-2 latent,
CMP-4 accepted, CMP-6 duplicate of FBK-8). Task 4.2 (`/simplify`, fix-diff `/code-review`)
skipped by the owner. Frontend 253 tests; `npm run e2e` 11/11.
- `routes.tsx`: one pathless root route with `errorElement: <RouteError />` wraps every route.
  `RouteError` shows no error text.
- `lib/format.ts`: `parse(time)` returns null for an invalid date; every formatter (also
  `formatRelative`) returns "Unknown" then.
- `components/Loaded.tsx`: `Loaded` takes `isFetching?` (failed only when not fetching);
  `DetailLoaded({ query, gone, failed })` (404 → `DeadEnd` gone, also over data; data; failed →
  `DeadEnd` with `onRetry={refetch}`; else `Loading`). Detail pages render `RecommendationView` /
  `IssueView` inside it; failed messages lost "Please refresh the page".
- `DeadEnd`: `h1` with `tabIndex={-1}`, focused on mount; no `role="alert"`; optional Try again.
  Tests query the level-1 heading.
- `useScrollToHash`: module-level `handled` set of location keys. Deviation: test-only
  `forgetScrolledEntries()`, cleared in `test/setup.ts` after each test, because every memory
  router starts at key "default".
- `Loading` (`role="status"`) used by `Loaded`, the detail gate, `AppShell`, `OnboardingPage`,
  `RecommendationList`, `RequireAuth`, `LandingPage`.
- Added beyond the tasks: e2e `dashboard.spec.ts` "a missing recommendation is a dead end with a
  focused heading" (read-only, `e2e-dashboard`).

**Root config fixes, review sweep: compose, env template, package.json** (MVP+, fix release)  ✅ shipped in v0.12.74

Archived: `openspec/changes/archive/2026-11-15-root-config-review-fixes/`. Spec: delta to `developer-tooling` ("Docker
development mode stays local and current"). `Bug_Backlog.md` batch 70 (ROOT-1…ROOT-10 fixed), the
last module of the full review sweep (complete 2026-11-15). Task 5.2 (`/simplify`, fix-diff
`/code-review`) skipped by the owner. Backend 1993 tests; no e2e (no browser flow change).
- `docker-compose.yml`: `x-postgres-env` anchor (service env), healthcheck
  `pg_isready -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"`, `DATABASE_URL` the one repeated literal;
  backend `127.0.0.1:8000:8000`, frontend `127.0.0.1:5173:5173` with `VITE_WATCH_POLLING: "true"`;
  Redis without `ports`; no `DJANGO_SETTINGS_MODULE` in `environment`.
- `vite.config.ts`: `server.watch` `{ usePolling: true, interval: 300 }` when
  `VITE_WATCH_POLLING=true`; `host: true` kept (LAN phone testing, accepted).
- `development.py`: `DEBUG = env.bool("DJANGO_DEBUG", default=True)`.
- `tests/test_env_example.py`: `ast` collects first string arguments of `env(...)`, `env.*(...)`,
  `env_list`, `env_words`, `env_json`, `env_mapping` in `base.py` and `production.py`; each must be
  `NAME=` or `# NAME=` in `.env.example` (allow-list `DJANGO_READ_DOTENV`). The development DEBUG
  test runs `config.settings.development` in a subprocess. Deviation: 19 settings added, not 17
  (`GITHUB_OAUTH_REDIRECT_URI`, `EXPERIENCE_THRESHOLDS` read through helpers the review's grep missed).
- Root `package.json`: `format:scripts:write`, `engines.node >=22` (also in `package-lock.json`'s
  root entry).
- Not run: `docker compose config` / `up --build` (no Docker on this machine); the compose file
  was parsed with PyYAML. CLAUDE.md §7 Future keeps the fresh-`.env` compose check.

**Fix-diff review of 0.12.70–0.12.74** (MVP+, fix release)  ✅ shipped in v0.12.75

No OpenSpec change (the fixes follow the existing specs). `Bug_Backlog.md` batch 72 (CR7-1…CR7-10,
all fixed; owner: fix all). Backend 1996 tests, frontend 256; no e2e. Each fix has a test that
fails on the old code, except CR7-5.
- `feedback_report.load(since)` no longer takes versions; `build(..., versions=)` settles every
  event, then drops other versions' rows and the unattributed counts. The command passes
  `--config` to `build`.
- `jobs._finish_and_follow_up`: a first `on_commit` (`mark_committed`) marks the commit. An
  exception after it is logged ("Follow-up task of job … not queued" for `BrokerError`,
  "Follow-up of job … failed" otherwise), and one before it is raised. With a hook,
  `select_for_update` on the user's active jobs, ordered by pk, runs before `finish_job`.
- Frontend: `OnboardingPage` `signIn` ORs the failure and the start error. `useDismiss` counts
  from `onMutate` (`begin`/`answered`). The rollback skips lists (`listOf`: key path without
  `page`) that already hold the item. `DismissVariables.visit` comes from the `PageVisit`
  context (`useVisitOf(route)` in `SignedInLayout`, a counter per route change), and
  `DismissButton` matches it. `formatRelative` picks the unit after rounding. `evidence.ts`
  builds both category maps from `CATEGORIES`.

**Cache generation for data deletion** (MVP+, fix release)  ✅ shipped in v0.12.76

OpenSpec change `etag-cache-generation` (MODIFIED "Delete GitHub-derived data" in `data-controls`:
new scenario "Cached response written after deletion"). `Bug_Backlog.md` SVC-16 fixed, the root
fix for SVC-6 and SVC-15. Backend 2007 tests; no e2e, no API change. `/simplify` (`Bug_Backlog.md`
batch 73) and a fix-diff `/code-review` (batch 74, owner: fix all) ran before commit.
Also README "Screenshots" (`docs/screenshots/`: dashboard, detail, skills, saved and hidden; taken
from the owner's real local profile with a Playwright script against the dev stack, not kept;
the save and dismissal made for the saved page were undone and their feedback events deleted)
and `*.png binary` in `.gitattributes`. Public-release recheck 2026-11-16 (`ideas.md` §5).
- `User.github_cache_generation` (migration `accounts/0006`). `delete_github_data` bumps it with
  `F() + 1` and clears `display_name` in one `update()`; the purge still runs on commit.
- `GitHubClient.for_user` reads token and generation in one query (not from the passed `User`,
  which may predate a deletion); a client on the user's own scope sets `_owner`. After an ETag
  `cache.set`, `_still_current()` re-reads the generation; changed or user gone → `cache.delete`.
  A `DatabaseError` there is logged and counts as stale (fail closed: one cache miss). The check
  always runs after a set: the shared backoff state cannot tell whether this thread's write
  landed (CR8-1). Public-scope clients never check. The passed `user` is refreshed after the
  bump, so a later full save keeps it.
- `_purge_later` removed. `purge_user_github_cache` returns whether it succeeded; when the purge
  at commit fails, `data_deletion._purge` queues `github.purge_user_cache`
  (`GITHUB_CACHE_BACKOFF_SECONDS` countdown, `PURGE_ATTEMPTS` = 3 tries, eager: first try is the
  last, broker error logged by `on_commit(robust=True)`). The generation covers only entries
  written after the deletion, so this retry is what clears older ones (CR8-2).

**CodeQL fixes** (MVP+, fix release)  ✅ shipped in v0.12.77 (ranking-visible through data, rarely)

No OpenSpec change (the fixes follow the existing specs). `Bug_Backlog.md` batch 75 (CQ-1…CQ-4),
from the first CodeQL default-setup scan after the repository went public on 2026-11-16 (PUB-3
done: private vulnerability reporting, secret scanning with push protection, Dependabot alerts,
`main` ruleset with a pull request and the six CI checks, repository admin bypass; CodeQL
default setup, not a workflow file). Backend 2013 tests; no e2e, no API or ranking-config change.
- `profiling/text._HTML_COMMENT`: `<!--(?:-?>|.*?(?:--!?>|\Z))`, as the HTML parser ends a
  comment. Profile, manifest and issue evidence after a `--!>` comment is no longer dropped.
- `profiling/readme.badge_skills`: host from `urlsplit(...).hostname` (lowercased, no port or
  credentials), matched by `_on(host, domain)` (exact or subdomain) for `shields.io` and
  `skillicons.dev`. Devicon detection still looks for "devicon" anywhere in the URL (a path
  check, not a host check; not flagged).
- CSP tests (`tests/test_content_security_policy.py`, `apps/frontend/csp.config.test.ts`) match
  `<script>` case-insensitively. The frontend one was not flagged yet (same pattern).
- Alerts are visible only with write access: read them in the Security tab (or `gh api` once
  `gh` is installed); they close when the fix reaches `main` and CodeQL re-runs.

**Migration round trip** (MVP+, fix release)  ✅ shipped in v0.12.78

OpenSpec `migration-round-trip` (ideas.md §15, "A generic data-migration round trip"); spec
`developer-tooling` gains "Database migrations reverse and reapply cleanly". Test only: no
model, migration, API or ranking change; backend 2014 tests; no e2e.
- `tests/test_migration_round_trip.py`: `MigrationExecutor` takes every migrated app (contrib
  included, since `auth`/`admin` depend on `accounts.User`) to zero, checks only
  `django_migrations` is left, reapplies the graph's leaf nodes, then compares an introspected
  schema (tables, column types and nullability, constraint/index names with columns and kinds)
  and checks the v1/v2 seeds are back with exactly one active. About 18 s.
- Deviation: the design compared the seeded configs before and after; in the full suite an
  earlier transactional test has already flushed them, so they are checked only afterwards.
- Proven to bite with a scratch migration: `RunPython(f)` without a reverse raises
  `IrreversibleError` naming `feedback.9999_scratch`; `RunSQL` with a `noop` reverse leaves
  `scratch_left` behind and fails the zero-state check.
- `tests/test_seed_migrations.py::test_real_migrations_round_trip` kept (it pins `v2` active
  after the recommendations-only round trip).
- CONTRIBUTING.md: every `RunPython`/`RunSQL` needs a reverse.

**Task dispatch and failure logs** (MVP+, fix release)  ✅ shipped in v0.12.79

OpenSpec `task-dispatch-and-failure-logs` (ideas.md §15: "One dispatch after commit helper", "One
traceback rule for job failures"; `Bug_Backlog.md` SIM-10 fixed); spec `sync-jobs` gains "A
refused task send never fails committed work" and "Unexpected job failures keep their
traceback". No API, migration or ranking change; backend 2030 tests; no e2e.
- Bug fixed on the way: with the broker down, `POST /api/v1/profile/sync` and restoring a
  dismissed repository answered 500 although the job / restore was committed (`_start_job` sent
  in a non-robust `on_commit`). Now 202 / success, the PENDING job is re-sent by job recovery.
- `services/dispatch.py`: `send(task, *args, about="", **options) -> bool` (`delay`, or
  `apply_async` with options, so tests patching `.delay` still work) and `after_commit(...)`.
  Catches only `kombu` `OperationalError`, logs "Task <name> not queued (<about>)" at WARNING
  with traceback, never the arguments. Other errors propagate (unlike Django's `robust=True`).
- Users: `_start_job`, `_requeue` (recovery continues past a refusal; the job keeps its bumped
  `updated_at`, so it is tried a waiting period later), `queue_revocation`, `data_deletion._purge`.
  `freshness.start_due_generations` lost its `BrokerError` catch; `_finish_and_follow_up` its
  broker branch ("Follow-up task of job N not queued" message gone; the catch-all for inline
  errors stays). The backlog keeps `send_refreshes` (unmarks refused rows; SIM-11 open).
  `revoke_replaced_token` (legacy messages) still calls `.delay` inside a task.
- `services/errors.log_failure(logger, code, exc, message, *args, expected=())`: in
  `services/errors.py`, not `retry.py` (pure policies). `run_tracked_job` now logs a bug at
  ERROR with traceback (was a warning); `revoke_later` passes `expected=(OAuthError,)` and now
  also logs expected final failures at WARNING ("GitHub revocation failed: <code>"; the old
  "GitHub revocation failed unexpectedly" message is gone); `_refresh` unchanged in effect.
- Deviation: the proposal named `POST /api/v1/sync`; the endpoint is `/api/v1/profile/sync`.
- Tests: `tests/test_task_dispatch.py` (helper, sync/restore with a refusing broker, recovery,
  database error, log levels, no token); `test_job_follow_up`, `test_recommendation_generation`
  (sweep past a refused send) and `test_github_review_fixes` updated.

**Feedback ids and signal enum** (MVP+, fix release)  ✅ shipped in v0.12.80

OpenSpec `feedback-ids-and-signal-enum` (ideas.md §15: "Feedback services take ids", "Difficulty
signal names in the API schema"; `Bug_Backlog.md` SIM2-11, CR-9 fixed); spec `issue-matching`
gains "Difficulty signals are declared in the API schema". OpenAPI addition only (contract stays
`1.0.0`, response bodies unchanged); no migration or ranking change; backend 2038 tests, frontend
256; no e2e (no browser flow changed).
- `services/feedback.py`: `record(user, recommendation_id, ...)`, `save(user,
  recommendation_id)`, `dismiss(user, repository_id, reason)`; `_current` takes a pk.
  `feedback/api._own_recommendation` became `_own_repository_id` (`values_list`, 404 for another
  user's id); views pass ids. 47 test call sites moved to `.pk` / `.repository_id`.
- `issues.models.DifficultySignal` (TextChoices, no migration: JSON column). `classify._vote`
  takes it; `LEVEL_VOTERS` uses its members.
- `issues/serializers.py`: `DifficultyVoteSerializer`, `DifficultyEvidenceSerializer` (top keys
  optional) and `DifficultyEvidenceField` (a `DictField` with `@extend_schema_field`): schema
  only, stored evidence passed through. `ENUM_NAME_OVERRIDES["DifficultySignalEnum"]`.
- Frontend: `DifficultySignal` exported from `src/api/types.ts`; `SIGNAL_TEXT:
  Record<DifficultySignal, …>` with an `isKnown` guard for unknown stored names (FI-4). Proven:
  removing the `comments` entry fails `tsc` (TS2741).
- `tests/test_issue_signal_wording.py` (regex over `evidence.ts`) replaced by
  `tests/test_difficulty_signals.py`: classifier writes exactly the declared set, stored evidence
  validates against the schema serializer, schema names the enum, detail body unchanged for an
  unknown stored signal.
- Deviation: the ownership helper returns the repository id only (the pk is the URL's), not a
  `(pk, repository_id)` pair as tasks.md said.
- Review before commit (0.12.78–0.12.80 together): `/simplify` batch 77 (SIM6-1…SIM6-8 fixed)
  and fix-diff `/code-review` batch 78 (`Bug_Backlog.md`): CR9-1 `dispatch.after_commit(...,
  robust=True)` for `queue_revocation` (any send error logged, later on-commit callbacks still
  run); CR9-2 `feedback._current(user, pk)` filters by user; CR9-3 `run_tracked_job` passes
  `expected=(PermanentJobError,)`; CR9-4 round-trip test reapplies in `finally`; CR9-5
  `revoke_replaced_token` uses `dispatch.send`; CR9-6 `_requeue` logs after a successful send;
  CR9-7 `record_revocation_failure` audits only (task logs once); CR9-8 `evidence.ts` `Vote`
  derived from generated `DifficultyVote`. CR9-9, CR9-10 rejected.

**Dependency security updates** (fix release)  v0.12.81

OpenSpec `dependency-security-updates` (`Bug_Backlog.md` batch 79, DEP-4…DEP-10). The weekly audit
failed from 2026-12-07. Lockfiles only, all inside the declared ranges; no spec change.
- Django 5.2.20 (`uv lock --upgrade-package django`); root `cross-spawn` 7.1.2.
- `audit-accepted.json` is empty: the `picomatch` entry (DEP-3) was reported as unused.
- Frontend: `react-router` 8.5.5, `vite` 8.4.5 (with `rolldown` 1.5.1), `cross-spawn` 7.1.2
  (install run by the owner).
- Found by the audit on 2026-12-23 (DEP-8…DEP-10): `sqlparse` 0.6.1, `es-toolkit` 1.54.0,
  `parse5` 8.1.1 (brings `entities` 9.0.0; frontend install run by the owner).

**Keyword search, expiring tokens, sign-in and account operations**  v0.12.82

Five OpenSpec changes in one release; API additions only, no ranking change.
- `search-within-recommendations`: `q` on `RecommendationFilter` (`Exists` on topics, so no
  duplicate rows) and the dashboard search box.
- `github-keyword-search`: `KeywordSearch` / `KeywordSearchResult`, `services/keyword_search/`,
  `recommendations/search_api.py`, job type `KEYWORD_SEARCH`, page `/app/search`. Extracted without
  behaviour change: `services/repositories/batch.py` (threaded analysis),
  `services/discovery/developer.py`, `storage.store_search_results`.
- `expiring-github-tokens`: `services/github/credentials.py` (claim, renew, poll, take over), one
  repeat after a 401 in user clients, renewal before revocation. Migration `github.0003`.
- `sign-in-flow`: pending sign-in record with PKCE verifier and return path, `SignInAgain`,
  `returnPath.ts`, `POST /auth/logout-others`. Migration `accounts.0008`.
- `account-operations`: `deactivate_user` / `reactivate_user`, audit retention task,
  `rotate_token_encryption`, `due_profiles` skips deactivated and idle users. Migration
  `accounts.0007`.
- Tests patched to the moved code: `test_discovery_repository_data.py`
  (`services.github.storage.upsert_repository`), `test_repository_analysis.py`
  (`services.github.credentials.decrypt_token`), `feedback.test.tsx` (dialog text).
- Checked against real GitHub on 2026-12-26: sign-in with PKCE and the return to a recommendation
  page; one keyword search (51 s, 20 repositories analyzed; numbers in its `design.md`).
- Audit retention: the owner chose 90 days for failed sign-ins too (365 was proposed).
- Carry-over: `expiring-github-tokens` stays open (tasks 1.1 and 5.3): token answer, refused
  refresh and revocation are not yet checked with a test app whose tokens expire.

**Steadier GitHub syncs, repository choice, account and sample pages**  v0.12.83

Twelve OpenSpec changes in one release. OpenAPI `2.0.0`, path unchanged. No scoring change; how a
profile is built changes, which the benchmark cannot judge.
- `github-request-resilience`: one repeat in `GitHubClient`, streamed bodies with a limit, public
  events and pull request search fail on their own.
- `partial-profile-syncs`: optional steps, `coverage` in the sync status, no cooldown after a sync
  that was cut short (`sync.cut_short`).
- `lasting-contributions`: links outlive the events; counts take the maximum; kept repositories are
  re-checked by GitHub ID when their metadata is stale.
- `nested-manifests`: recursive tree, at most 8 files per repository, own repositories only;
  `Repository.manifests_read_at` skips unchanged ones (migration `repositories.0012`).
- `choose-profile-repositories`: `UserRepository.counts_for_profile` (`repositories.0011`),
  `services/profiling/choice.py`, `analysis` in the sync status.
- `github-usage-report`: `services/github/usage.py`, `metadata.github_usage`, command.
- `github-api-version-2026`: `API_VERSION`, part of the ETag cache key; `check_github_api` and its
  weekly workflow.
- `trim-github-profile`: five columns dropped (`github.0004`; going back restores empty columns).
- `account-page`, `session-renewal` (`services/sessions.py`; background work reads a renewed session
  as a sign-in), `idle-repository-refreshes`, `sample-page` (`services/evaluation/sample.py`).
- Reviews before commit: `/simplify` (batch 80), `/code-review` (batch 81, all fixed),
  `/security-review` (no findings).
- Carry-over: when this entry was written the test suites, the browser tests and the migrations had
  not been run on this code, by the owner's decision; lint, types and schema checks passed.
- Update 2026-12-27: ten of the twelve changes are archived. The real sync, discovery and
  disconnect on the new API version were done. `nested-manifests` was compared on the owner's
  account: `numpy` and `openapi` correct, `jquery` and `bootstrap` wrong (a copied plugin's
  `package.json`), accepted as a known limit. `lasting-contributions` was accepted on its tests, the
  account has no pushes to other repositories. Still open: README screenshots (`account-page` 3.2)
  and the first workflow run after the merge (`github-api-version-2026` 2.3, 3.3).
- Update 2026-12-28: the first run of the "GitHub API check" workflow passed on `main` (0.12.83, no
  database); `github-api-version-2026` is archived.


**Refreshes that say what they are doing, past contributions shown**  v0.12.84

Nine OpenSpec changes, all archived. The API only gains fields (OpenAPI stays `2.0.0`). No ranking
change.
- `job-waiting-state`: `SyncJob.retry_at` (`jobs.0009`), the error code also while RETRYING, `waiting`
  after a minute, `ON_FAILED` instead of a hook passed by the task. The time in a text needed a timer
  (`useRetryTime`): React Query does not render again for an unchanged answer.
- `user-jobs-first`: `UPKEEP_PRIORITY` on the three refresh tasks.
- `step-progress-counts`: `services/job_progress.py`, from the metadata a job stores to resume.
- `refresh-result-cues`: `Recommendation.first_recommended_at` (`recommendations.0007`), `is_new`
  against the last completed sync, tab title (`features/sync/tabTitle.ts`). "Ready" also waits for a
  newer analysis and discovery, which the plan had missed.
- `background-work-health`: the job recovery stores its last run in the cache; `background_work`.
- `show-past-contributions`: a yes or no, no number, since the stored count can be too low.
- `report-merged-contributions`: both the link and its latest contribution must be after the feedback.
- `partial-search-answers`: found by `/code-review` (Bug_Backlog CR11-1, older than this release).
  `incomplete_results` of both searches; owner's decisions: say it on the dashboard, no second request.
- `/simplify` before the commit (Bug_Backlog batch 83): `usePipelineJobs`, `isWorking`,
  `newly_recommended` in `services/ranking/freshness.py`.
- `measure-pull-request-languages`: measured on 8 public accounts chosen by Claude at the owner's
  request (names not recorded): 101 of 249 pairs not touched (41%, limit 10%), so the command stays and
  the correction gets its own change (`ideas.md` "GitHub").
- README screenshots retaken (`account-page` 3.2, archived): the owner's profile in a temporary copy of
  the local database, with two saves and one dismissal made only there; copy and session deleted.
- Tests: `test_rank_constraint` created rows with today's models on an old schema and left that schema
  behind when it failed; it now creates them first and always migrates forward.
- `/security-review` before the commit: no findings.
- Checked: backend 2,517 and frontend 356 tests, script tests, lint, types, build. Browser tests not
  run (no browser flow or e2e file changed).
- Checked by hand on 2026-12-28, after archiving, with a real Redis: without a worker a new sync had
  `waiting: true` after a minute and finished once a worker ran (read from the status API; the page text
  is covered by its tests). With one thread, the sync, its discovery and its generation ran before 6
  refreshes queued earlier. The owner saw the tab title and the "New" mark in a browser.


**A profile you can correct, evidence from what you changed**  v0.12.85

Nine OpenSpec changes, eight archived on 2026-12-29. Open: `learning-goals` 5.2, a goal with a real
discovery. The API only gains fields and endpoints (OpenAPI stays `2.0.0`). Migrations:
`developers.0003` to `0006`, `repositories.0013`. No new scoring configuration.
- `contributed-topic-evidence`: source `contributed_topic` (0.30), separate because `topic` counts as the
  user's own repository in reasons. On the one real profile SQL disappears, FastAPI and SQLAlchemy go
  from 0.99 to 0.30. 0.30 stays (owner decision 2026-12-29).
- `pull-request-language-evidence`: `UserRepository.merged_pr_files` (kinds of file per pull request
  number, `null` = incomplete list), at most `GITHUB_CONTRIB_MAX_FILE_READS` (50) reads a sync, forks
  skipped, a project that refuses access skipped for the rest of the sync. Closes K-7.
- `honest-profile-texts`: summary limit 0.5, "last seen", privacy page; `first_observed_at` and
  `implies_interests` deleted.
- `own-stack-filters`: interface only.
- `specific-interests`: "Open source" in `UNMATCHED_INTERESTS`; contribution weight 0.60 to 0.30 (owner
  decision 2026-12-29). NDCG@10 0.9654 to 0.9661 on `benchmark-v1`; `holdout-v3` added and used, no metric
  worse on any holdout.
- `catalog-httpx-aiohttp-mcp`: no benchmark project uses the three skills, so the benchmark shows nothing;
  8 of the 39 scores of the real profile move. Released without a benchmark win (owner decision 2026-12-29).
- `leave-out-contributions`, `hide-skills-and-interests`: stored choices, then an analysis of stored data.
- `learning-goals`: `DeveloperProfile.learning_goals`, at most three, strength 0.40 in the ranking. A failed
  discovery is now followed by a generation (owner decision 2026-12-29, for every failed discovery),
  which reverses the rule of Phase 8a in `data-controls` and `recommendation-engine`.
- Deviation from the ranking rule: the evidence changes (first two), the catalog and the goals have no
  benchmark win, because the benchmark starts from finished skills and contains none of the new ones.
- `/simplify`, `/code-review` and `/security-review` before the commit (Bug_Backlog batches 85 and 86).
  The review found that pull request file names went into the Redis cache; `/simplify` had passed over it.
- Checked: backend 2,607, frontend 372, script 43 (1 skipped) and browser 12 tests, lint, format, types,
  OpenAPI drift, benchmark. The test run found one bug (focus lost after hiding an entry, CR12-11).
  Tried on a temporary copy of the local database, without GitHub: migrations, `reanalyze_profiles`,
  leaving out a project and hiding entries (both undone without a trace), the pages in a browser.
  Then on the local database itself (backed up first): migrations and two refreshes. The first sync read
  all 9 pull requests (39 requests, 24 s), the second none (24 requests, 13 s). The file rule corrects the
  evidence (TypeScript in one project from 5 pull requests to 1) but moves no confidence of this profile;
  the owner keeps it. The discovery after the changed profile took 485 requests, and 34 of 40
  recommendations are new; a few are lists or course material (K-4).


**More facts about each project, discovery that looks further**  v0.12.86

Eight OpenSpec changes from the module `repositories` of `ideas.md`, five archived on 2026-12-29. Open:
`contribution-file-facts`, `spread-star-ranges`, `stored-projects-as-candidates`. The API only gains
fields and values (OpenAPI stays `2.0.0`). Migrations: `repositories.0014` to `0018`,
`recommendations.0008`. No new scoring configuration.
- `contribution-file-facts`: `.github/ISSUE_TEMPLATE` listed when the community profile reports no
  template (at most one request more); `Repository.contributing_url`, checked to be on github.com.
- `issues-with-open-pull-requests`: closing keywords in the pull request sample already fetched;
  `Repository.issue_pull_requests` (issue number to last change). First step only: a note.
- `newcomer-merges`: `RepositorySnapshot.occasional_mergers_90d`. Worded "occasional contributors", because
  7 of 80 people counted in a check were long-time contributors.
- `refresh-what-users-keep`: the refresh backlog covers saved projects of active users; dismissed
  candidates count for no cap, size or analysis.
- `issue-language-note`: `Repository.issue_language` from the script of the titles; empty when none.
- `search-one-project`: `KeywordSearch.outcome`; `keyword` widened to 140 characters. Star limits do not
  apply to a project the user names.
- `spread-star-ranges`: every second query in plan order asks up to two thirds of the band on a logarithmic
  scale (ten times the lower bound when open).
- `stored-projects-as-candidates`: source `stored_match`, `DISCOVERY_STORED_MATCHES` (10), at most the 2,000
  most recently pushed projects ranked.
- Deviation: the last two were to be judged blind by the owner before release; that is still open (K-8),
  as is the measurement of the stored ranking.
- Checked when this entry was written: ruff, mypy, migration check, OpenAPI sync, frontend types, lint and
  format, `openspec validate --strict`. Backend, frontend and browser tests passed later on 2026-12-29, with
  0.12.87 (below). Not run: script tests and `check_github_api`.


**Issues that fit you, in one list**  v0.12.87

Six OpenSpec changes from the module `issues` of `ideas.md`; `offers-on-issues` archived on 2026-12-29, the
other five open. The API only gains fields,
values and `GET /api/v1/issues` (OpenAPI stays `2.0.0`). Migrations: `issues.0003`,
`recommendations.0009` and `0010`, `repositories.0019`. No new scoring configuration.
- `match-issues-by-content`: `technologies.detect` leaves out code blocks and version lines; a labeled issue
  without a technology is matched by the project's main language (reason type `language`); command
  `issue_sheet`. Known limit: a lone line "Upgrade to Django 5.2" still counts as a version line.
- `evidence-for-beginner-issues`: `beginner` needs a vote of a label or of documentation work.
- `issues-not-ready-to-start`: `labels.ready` and GitHub's type "Epic".
- `issue-kind-and-opener`: feature words in titles; `opened_by_project`.
- `issue-list`: page and endpoint; `Recommendation.matching_issue_count`; guide and setup facts on the
  issue page.
- `offers-on-issues`: one page of newest comments per project, `Repository.issue_offers` (issue number to
  date). Found 4 of 6 known offers, measured before the phrases were narrowed in the review.
- Deviation: the first three were to be accepted by the owner's blind sheet before release; that is still
  open (K-9). No grades exist yet.
- `/simplify` (batch 87), `/code-review` (batch 88) and `/security-review` (batch 89) of the uncommitted code
  of 0.12.86 and 0.12.87. Owner decisions: a stored match competes again in every run; private repositories
  are refused in the client and answered as "not found".
- Checked when this entry was written: ruff, mypy, migration check, `openspec validate --strict`,
  frontend types, lint and format. The review agent ran the backend tests once before the fixes: 5 failed,
  all addressed since. Not run then: frontend, script and browser tests, `check_github_api`.
  Screenshots not retaken.
- Update 2026-12-29: all checks pass: backend tests (2858), frontend tests (399), browser tests (13), ruff,
  mypy, migration check, frontend lint, format, types and build. Still open: script tests,
  `check_github_api`, screenshots.
- Second `/code-review` (batch 90, 2026-12-30), all fixed. Owner decisions: a partial GitHub search is always
  said on the page (`KeywordSearch.incomplete`, `recommendations.0010`); the page of recent pull requests is
  read with `store=False`, which costs one full request per activity refresh; a project with only HTML and CSS
  has no main language.
- Second `/security-review` (batch 91, 2026-12-30): no findings, two notes. A GitHub answer without `private`
  is now an invalid response. No cleanup of older private rows: by the owner's word no installation ever ran
  with `GITHUB_OAUTH_SCOPES` set.
- Update 2026-12-30, after batch 91: the whole test suite passes: backend (2872), frontend (402), browser (13)
  and script tests (43, 1 skipped). Also ruff, mypy, migration check, `openspec validate --strict`, frontend
  types, lint, format and build. Still open: `check_github_api`, screenshots.


**Saved, hidden and searched projects; stricter production start**  v0.12.88

Thirteen OpenSpec changes from the modules `recommendations`, `feedback` and `core` of `ideas.md`. Eleven were archived
2026-12-30; `distinct-card-reasons` and `preview-config-on-stored-list` wait for the sheet of K-9. Two more are specified but not built: `admin-through-github` (owner, 2026-12-30: "not now") and
`hide-issue` (after K-9 and `issue-list`). The API only gains fields, values and endpoints
(`POST /saved/{repository_id}`, `POST` and `PATCH /dismissed/{repository_id}`; OpenAPI stays `2.0.0`). Migrations:
`feedback.0007` to `0010`, `recommendations.0011`. No ranking change.
- `distinct-card-reasons`: `features/recommendations/cardReasons.ts` chooses three reasons; score, order and
  stored reasons stay.
- `saved-projects-keep-match`, `issues-of-saved-projects`: each generation also ranks saved projects outside
  the pool; label, reasons and issue ids are kept on `SavedRepository`.
- `act-on-search-results`: save and hide by repository id, only from the user's latest search;
  `KeywordSearchResult.issue_ids`.
- `preview-config-on-stored-list`: command `preview_config`, no verdict.
- `undo-keeps-saves`: `DismissedRepository.saved_at`; `reason-after-hiding`: the menu next to Dismiss is gone;
  `already-known-is-no-miss`; `feedback-event-context`: `signal_scores` and issue facts on the event, never
  returned by the API.
- `startup-checks-limits-and-schema`: check `core.E061`, refusal while migrations are missing. A database that is
  ahead is allowed, one that cannot be reached only gives a warning. Found on the way: Celery only logs an error raised by a
  signal handler, so worker and beat had started with invalid settings; they now stop with `SystemExit`.
- `health-by-database-only`: 200 and `degraded` without Redis; last success of every periodic task.
- `no-stored-answers`: `ResponseHeadersMiddleware` (was `ContentSecurityPolicyMiddleware`).
- `readable-error-logs`: `details.error_id`; `code` and `state` are masked only as whole or OAuth names.
- `/simplify` (batch 92), `/code-review` (batch 93, all fixed) and `/security-review` (batch 94, no findings). Owner
  decisions: a project whose name was taken shows its old name without a link; a check from before a
  restore asks to search again.
- Known limits: `DB_CONN_MAX_AGE` has no system check; the note "Renamed or deleted on GitHub" can stay for good on
  a hidden project that is in no pool; searches from before the fix keep the old "you hid it" text; the log
  filter does not fully mask a password in an address that contains an unescaped `/`, `@` or quote.
- Checked when this entry was written: ruff, mypy, migration check, OpenAPI sync, frontend types, lint and format,
  `openspec validate --strict`. Full test run afterwards, 2026-12-30 (batch 95): backend 3,012, frontend 432 and browser
  14 passed, frontend build fine; one wrong test fixed. Not run: `check_github_api`. Screenshots not retaken.
- Measured on a migrated copy of the local database: a generation with 200 saved projects outside the pool 1.4 s
  (0.4 s without); ranking 168 stored projects in a discovery 0.5 s (`stored-projects-as-candidates` 1.4). At its limit of
  2,000 projects that ranking could take about 6 s.
- `openspec archive` stopped for `health-by-database-only` and would have for `reason-after-hiding`, because each replaces
  a scenario; the old scenario was removed from the main spec first.


**Clear production start, judging tools, browser tests for every page**  v0.12.89

Fifteen OpenSpec changes from the modules `config`, `evaluation` and `e2e` of `ideas.md`, coded 2026-12-31. Nine are archived, six open:
backend 3,162, frontend 433, scripts 54 (1 skipped) and 40 browser tests pass.
`e2e/pages.spec.ts` found four more mistakes on its first run (batch 101), fixed. No API change, no
migration, no ranking change.
- `name-the-wrong-setting`: `SettingsEnv` in `base.py` names the setting; `core.W005` for misspelled names.
- `settings-match-promises`: allowed scopes (`core.E062`), `STATED_PERIODS` tied to the privacy page (`core.W006`).
- `production-start-safeguards`: `core.E063` to `E066`; `core.middleware.CommonMiddleware` skips the host check for the
  health address only; no Celery result store.
- `production-image`: `collectstatic` in the image, WhiteNoise inside `ResponseHeadersMiddleware`; CI job `production-image`.
- `blind-sheets-that-decide`, `judge-in-terminal`, `project-sheet`: `services/evaluation/blind.py`, `judge.py`,
  `project_sheet.py`. `stored_matches` and `discovery_input` moved out of `DiscoveryService` for it.
- `private-real-benchmark`, `holdout-record`, `evaluation-report-context`: `holdouts.py`, `context.py`.
- `longer-benchmark-pools`: `personas-v2`. On it v1 is ahead of v2 on all five metrics, inconclusive; v2 stays (owner, D10).
  The grades are not looked at again, because the rankings have been seen.
- `check-every-page-in-browser`: `pageProblems`, `e2e/pages.ts`, A11Y-1 to A11Y-4. `browser-tests-for-leaving`: a second seeded
  session. `browser-test-sign-in-to-results`: `scripts/e2e-github.mjs` on :8002. `seed-hard-cases`: users `e2e-awkward`,
  `e2e-sync-failed`, `e2e-waiting`, `e2e-nothing-found`; the project without a license of its plan was dropped, because such a
  project is never recommended.
- `/simplify` (batch 98), `/code-review` (batch 99) and `/security-review` (batch 100, no findings).


**Post-MVP**: personalized or feedback-based ranking, notifications, contribution tracking,
contribution plans, similar repositories, observability dashboards (Sentry, Prometheus, Grafana).

**Ideas** (`ideas.md`, unplanned; each needs an OpenSpec change). Since 0.12.22 ordered by when
an idea can ship. Can ship now (no ranking change), in suggested order:
the interface revamp (§18, owner request:
design direction first, one OpenSpec change per step), other §15/§5 platform items. Ranking-visible (†, must win on the
selection benchmark and not regress on a fresh holdout): IDF weighting, diversity, stated
preferences, contribution-success signals, opportunity qualifiers,
upstream dependencies, `similar_repo`, content-based `not_code`, and moving the label bands;
whether a ranking change must also be significant is decided once real developers enlarge the
benchmark. Shipped from it in this
series: bootstrap intervals (0.12.19), feedback report (0.12.20), label calibration report
(0.12.21), dismiss reasons (0.12.23), setup readiness (0.12.24), discovery yield report (0.12.25), post-analysis pool cleanup (0.12.26),
data versions (0.12.27), new seeds stored inactive (0.12.28),
rank constraint (0.12.29, T-12), Content Security Policy (0.12.30), JSON report writer (0.12.33, T-14), dependency audit (0.12.34), labeled-issue fetch
(0.12.35), released-name refresh (0.12.36), route-level id validation (0.12.37), browser tests on the production build (0.12.38), config review fixes (0.12.39), core review fixes (0.12.40), accounts review fixes (0.12.41), github review fixes (0.12.42), e2e seed review fixes (0.12.43), services review fixes (0.12.44), GitHub services review fixes (0.12.45), API client review fixes (0.12.46), auth review fixes (0.12.47), jobs review fixes (0.12.48), developers review fixes (0.12.49), repositories review fixes (0.12.50), issues review fixes (0.12.51), recommendations review fixes (0.12.52), feedback review fixes (0.12.53), profiling review fixes (0.12.54), app review fixes (0.12.55), routes review fixes (0.12.56), issue detail review fixes (0.12.57), e2e config review fixes (0.12.58), scripts review fixes (0.12.59), CI review fixes (0.12.60), public-release preparation (0.12.61), services/repositories review fixes (0.12.62), services/issues review fixes (0.12.63), services/discovery review fixes (0.12.64), services/matching review fixes (0.12.65), services/ranking review fixes (0.12.66), services/evaluation review fixes (0.12.67), recommendations view review fixes (0.12.68), fix-diff review of 0.12.66–0.12.68 (0.12.69), feedback interface review fixes (0.12.70), profile page review fixes (0.12.71), pipeline progress review fixes (0.12.72), shared components review fixes (0.12.73), root config review fixes (0.12.74; the full review sweep complete), fix-diff review of 0.12.70–0.12.74 (0.12.75), cache generation for data deletion (0.12.76), migration round trip (0.12.78), task dispatch and failure logs (0.12.79), feedback ids and signal enum (0.12.80), keyword search and the `accounts` P1 and P2 ideas (0.12.82), the `github` P1 and P2 ideas and the rest of `accounts` (0.12.83), the `jobs` ideas and what was left of `github` (0.12.84), the `developers` ideas and two more of `github` (0.12.85).
