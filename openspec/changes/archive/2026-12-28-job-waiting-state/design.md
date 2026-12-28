## Context

`decide_retry` is the one place that knows the wait: `Retry` carries a countdown without a reason, `Fail`
a code without a time. `run_tracked_job` stores RETRYING with the internal `error_detail` only.
`stalled` is computed when a job is read (`job_guard.is_stalled`), without a column. In the SPA,
`pipeline.STAGE_TEXT` maps a stage to a fixed text, and `messages.readyTime` already formats "14:05",
with the date on another day.

## Goals / Non-Goals

**Goals:** one source for reason and time; the same words on every page; no change to when jobs run.

**Non-Goals:** new retry rules; blocking a start before `retry_at`; anything for jobs outside `SyncJob`
(repository refreshes, revocations).

## Decisions

**D1. A column, not metadata.** `SyncJob.retry_at`, nullable, no default to fill in: adding it is instant.
Metadata is internal by specification and must not be read by the API for this. Computing the time from
`updated_at` is not possible, because the countdown is not stored anywhere.

**D2. The decision carries both.** `Retry` gets `code`, `Fail` gets `retry_after` (seconds or None, set
only for rate limits, also when the attempts ran out). The three other users of `decide_retry` ignore the
new fields. `run_tracked_job` turns them into `error_code` and `retry_at`.

**D3. Cleared in two places.** `claim_job` clears `error_code` and `retry_at` with the claim. `_end_jobs`
gets both as defaults (empty, null), which a caller overrides: a cancelled or lost job then never keeps the
reason of an earlier attempt. Recovery only requeues jobs that a claim has cleared, or RETRYING ones whose
time has passed, so it needs no change. Nothing reads `error_code` of an unfinished job today:
`needs_sync_at_sign_in` and the SPA check for FAILED first.

**D4. `waiting` is computed like `stalled`.** `job_guard.is_waiting(job, now)`: PENDING since `created_at`,
RETRYING since `retry_at` or else `updated_at`, more than 60 seconds ago. `created_at` and not
`updated_at` for PENDING, because recovery renews the latter. The minute is a constant next to the
function: it only decides when a sentence appears, so it is no setting. A long queue makes it true as
well, and the sentence is still right.

**D5. One helper for the texts.** `features/sync/messages.waitingText(job, now)` returns the sentence for a
waiting job, else null; `STAGE_TEXT` stays for running stages. `usePipelineStage` returns the text to show
instead of a stage name. Order: stalled, waiting to start, retrying, running. `readyTime` is split so that a
stored time can be formatted, not only seconds from now. A time that has passed is compared with the clock
when rendering. A poll with an unchanged answer renders nothing, so `useRetryTime(job)` renders once more
when the time passes; every component that shows one calls it. The recommendation list says "Preparing your
recommendations…" only while the generation works: the header explains the rest.

**D6. One mapping for failure hooks.** `ON_FAILED` (job type → hook) in `services/jobs.py`, read by
`run_tracked_job` and `_fail_lost`; the `on_failed` parameter goes away. `on_completed` stays with the tasks:
nothing repeats it. The rule in CLAUDE.md §7 about `_fail_lost` is replaced.

## Risks / Trade-offs

- [The clocks of server and browser differ] → The time is shown to the minute, and a passed time falls back
  to the text without one.
- [A failed step shows "Failed" in the onboarding list while the job waits] → As today; the sentence below
  the list explains it.
- [Tests compare `Retry` and `Fail` by value] → Their expectations gain the new fields; that is the test of
  D2.

## Migration Plan

`jobs.0009` adds the column and is reversible. During an update an old worker writes no `retry_at`: the page
then shows the text without a time.
