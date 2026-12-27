## Context

A job uses one client (sync) or several in threads (`analyze_batch`, one per worker, plus the search
client). Clients come from factories: `GitHubClient.for_user(user, cache_scope=...)`. Job metadata is
merged by key with `merge_metadata`, only while the job is held.

## Goals / Non-Goals

**Goals:** true counts at no extra request; nothing personal in the report.

**Non-Goals:** exact accounting across processes, or per endpoint.

## Decisions

**D1. A `GitHubUsage` counter object shared by a job's clients.** It has a lock, because discovery uses
threads. `for_user` accepts it as an optional argument; a client without one counts nothing. The
service creates it and passes it to every client it builds. A context variable would not reach the
worker threads.

**D2. Counted in `_get` and `_send`:** `requests` (every HTTP request, redirects and repeats
included), `conditional` (sent with a stored ETag), `not_modified` (304), `repeats`, `rate_limited`,
and per limit kind (`X-RateLimit-Resource`: `core`, `search`) the lowest `X-RateLimit-Remaining`.
Conditional and unchanged are kept apart for the user's own cache and the shared one: a low share for
the shared one would mean that GitHub's ETags differ between tokens, and that sharing saves nothing.

**D3. Stored as `metadata["github_usage"]`, added to what earlier attempts stored.** Written when the
service stops, also after an error, before the runner ends the job. A cancelled or reclaimed job
stores nothing (`JobCancelled` is ignored there), and a failure to store never hides the job's own
error.

**D4. The report has median, 90th percentile and maximum of requests per job type,** the unchanged
share per cache, repeats, rate-limited jobs and the lowest quota seen. Options `--since` and
`--json`, output through `core.reports.write_json`. Jobs without the key are counted apart. It never
prints a user, a job id or a repository.

## Risks / Trade-offs

- [Deleting GitHub data deletes jobs and their numbers] → Intended; the report covers what is left.
- [The quota is shared with the user's other tools] → The lowest value shows how close they came,
  not what ContribFinder used; the report says so.
