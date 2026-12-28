## Context

`recover_stale_jobs` is sent by the scheduler every `JOB_RECOVERY_INTERVAL_SECONDS` (5 minutes) and run by a worker,
so each run proves that both work. Probes call the health endpoint at any rate and without signing in;
`check_redis` uses a client with a 2 second timeout, while the cache waits up to `REDIS_SOCKET_TIMEOUT` (5
seconds).

## Goals / Non-Goals

**Goals:** a sign of life from existing work; a cheap and quick answer.

**Non-Goals:** asking the workers directly; which of the two is down.

## Decisions

**D1. The recovery task stores the time of its run in the cache.** One key, without an expiry: with one, a worker that
is down for long would turn from `late` to `unknown`. Written after the recovery, so a run that fails does not
count.

- Alternative: Celery's `ping`. It asks all workers and waits for answers, about a second per probe, and says
  nothing about the scheduler.
- Alternative: a database row. A table for one time; losing it with the cache only costs `unknown` until the
  next run.

**D2. A field of its own, not an entry in `checks`.** Everything in `checks` decides about 503. A separate field cannot
do so by mistake, and existing readers of `checks` see no new value.

**D3. Three intervals.** Computed from the setting, 15 minutes by default. One missed run is normal: a run that
waited a whole interval expires.

**D4. Read only when Redis answered.** The Redis check runs first; when it failed, the answer is `unknown` at once.
An error while reading is `unknown` too.

## Risks / Trade-offs

- [A worker busy for 15 minutes looks late] → Then user jobs have waited as long, which is worth knowing.
- [Clearing the cache gives `unknown` until the next run] → At most one interval, and it is not an alarm.
- [A public endpoint tells that background work is down] → It tells as much about the database today, and no detail.
