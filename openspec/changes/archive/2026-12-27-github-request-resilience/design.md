## Context

Every GitHub read goes through `GitHubClient._send`, always as a GET. `decide_retry` turns a raised
error into a Celery retry of the whole job. `REPO_README_MAX_BYTES` is applied only when a candidate
README is stored, after the full body was read, decoded and possibly cached.

## Goals / Non-Goals

**Goals:** absorb single hiccups inside one request; bound the memory one response can take.

**Non-Goals:** a circuit breaker, several quick repeats, a limit on the total size of a sync.

## Decisions

**D1. One repeat, in `_send`.** It covers `httpx.HTTPError` and status 500 and above, after
`GITHUB_RETRY_PAUSE_SECONDS` (default 1; 0 in the test settings, so tests stay fast). The first hop
and redirects count as one request: the repeat starts again from the original URL. Two timeouts plus
the pause take about 21 seconds, far below the heartbeat limit of 10 minutes. More repeats would only
hold a worker thread during a real outage, which the job's backoff handles better.

**D2. Rate limits are not repeated.** A 5xx that carries `Retry-After` is not repeated either: GitHub
named a wait, and the job retry respects backoff.

**D3. Stream the body and count decoded bytes.** `httpx.Client.stream` with `iter_bytes`, so a small
compressed body cannot unpack into a huge one. `GITHUB_MAX_RESPONSE_BYTES` defaults to 10 MB. Measured
on 2026-12-26: 100 public events are about 340 KB and a file tree of 10,000 entries 2.5 MB. A page of
100 issues can reach about 6.5 MB in the worst case (64 KB per body).

**D4. Over the limit is `GitHubResponseTooLarge`, a `GitHubClientError`.** It is therefore already in
`SKIPPABLE`: a sync skips that repository and keeps what it knew. Repository analysis records a
failure as for other client errors.

**D5. READMEs are cut, not refused.** The README method reads up to the limit plus four bytes and
drop the rest, so the storing code still sees that it was too long. A cut inside a UTF-8 character
drops that character. `RepositoryReadme.size` then means "at least this many bytes"; nothing reads it
today. The limit becomes part of the README's cache key, so changing the setting never serves a body
cut at the old limit.

**D6. Events unreadable means "unknown", not "none".** `_step_contributions` passes `None` for the
pushes. The link update then leaves `push_count` alone, and links with stored pushes are not removed.
Pull request search refused (any `SKIPPABLE` error) skips the step, as a 422 does today: without it,
the plan has no reliable basis.

## Risks / Trade-offs

- [Tests count requests on failures] → Tests that expect one request on a 5xx or timeout change to
  two; list them in the first task, and change no other expectation.
- [A repeat adds load during a GitHub outage] → One per request, and the job stops at the first
  request that fails twice.
- [A profile README above 200 KB loses its end] → Skills named only there disappear. Such READMEs
  are rare, and the limit already applies to projects.
