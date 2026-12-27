## Context

`GitHubSyncService.run` marks a failed step FAILED and re-raises. `run_tracked_job` asks
`decide_retry` whether to schedule a Celery retry or end the job. `services/jobs.py` imports
`services/github/sync.py`, so the sync cannot import the job runner. The metadata already holds
`repos_total`, `repos_capped`, `repos_truncated`, `languages_skipped`, the `dependencies_*` and
`contrib_*` keys. It stays internal by design (`SyncJobSerializer`).

## Goals / Non-Goals

**Goals:** a profile whenever the repository list was read; an honest summary.

**Non-Goals:** continuing the missing part later on its own; explaining each repository.

## Decisions

**D1. The sync decides, with the runner's rule.** `retry.py` gets
`decide_for_job(exc, attempts)`, which applies the attempt limit, the delay limit and eager mode.
`run_tracked_job` and the sync both call it. In an optional step, a `Fail` for a `GitHubError` other
than `GitHubAuthError` becomes SKIPPED; a `Retry` or any other error is raised as today.

**D2. After one such failure, no further GitHub request.** The remaining optional steps are marked
SKIPPED directly. GitHub just refused for good or for a long time, and asking on would break the rule
to stop when rate limited. The analysis reads stored data only.

**D3. `metadata["unfinished"] = {step: error code}`** records these skips. It separates them from a
skip that a refresh cannot fix (a user GitHub will not search). `start_profile_sync` ignores the
cooldown when the last completed sync has entries there. The request throttle still applies.

**D4. The previous data is never worse.** Languages, dependencies and links are replaced per
repository, so an unfinished step keeps what earlier syncs stored. Repositories not reached for the
first time count with their primary language and topics, which come with the list.

**D5. The summary belongs to the last completed sync, not to the latest job.** It is a field of
`SyncStatusSerializer`: `coverage`, null when there is no completed sync or when it predates the
needed keys. Fields: `repositories_total`, `repositories_read`, `repositories_unreadable`,
`repositories_truncated`, `manifests_total`, `manifests_read`, `contributed_total`,
`contributed_read`, `unfinished_steps`. A function in `services/github/sync.py`, next to the writer of
the keys, computes it, so the raw metadata never leaves the backend. A repository unreadable for
languages and for manifests counts once.

**D6. New key `dependencies_skipped`,** as for languages. Without it, "could not be read" would leave
out every manifest failure.

**D7. One sentence builder in `features/sync/messages.ts`.** It returns nothing when the coverage is
complete, so most users see no change. When GitHub's listing was itself truncated, the total reads
"more than N".

**D8. The resilience test fails every request in turn.** One small recorded sync; for each request
number, one run where it answers a lasting failure. Each run must end COMPLETED or FAILED with no
running step, and stored rows from an earlier sync must still be there. Exhaustive and repeatable,
which random failures would not be.

## Risks / Trade-offs

- [A completed sync starts discovery while GitHub is limiting requests] → Discovery then fails with
  its own message and keeps the earlier results, as today.
- [A user refreshes repeatedly during a long rate limit] → Each try ends at its first refused
  request; the start endpoint is throttled.
- [A first profile from primary languages only looks thin] → The page says which parts are missing,
  and Refresh is available.
