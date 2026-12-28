## Context

Tasks go through one Redis list. Celery's Redis transport already keeps one list per priority step (0, 3, 6,
9) and reads them from low to high number; a task without a priority is 0. So every worker reads the lists of
all priorities today, and nothing uses them. Read in the code of the installed versions (Celery 5.6.3,
kombu 5.6.2), not yet tried.

## Goals / Non-Goals

**Goals:** a user's job never waits behind waiting refreshes; no new thing to configure or forget.

**Non-Goals:** fairness between users; a guarantee while every slot runs a refresh (each takes seconds).

## Decisions

**D1. `priority=9` on the three refresh tasks.** Set in the task decorator, so `.delay` in the backlog and in
the release of a name send it without a change, and Celery keeps it on a retry.

- Alternative: two queues. Every worker command (`scripts/worker.mjs`, Compose, a later deployment) would
  have to name both, and a forgotten one is never read.
- Alternative: priorities on the user tasks. 0 is already the highest, so the upkeep has to go down.

**D2. Only the refreshes.** The other periodic tasks are few and short, and job recovery must not wait.

**D3. Checked against a real Redis.** The test settings run tasks inline, so unit tests can only show that
the tasks carry the priority. The order is checked once by hand with a stopped worker.

## Risks / Trade-offs

- [Constant user work starves the refreshes] → Not with the present load. The data then gets older, shown
  with its dates, and a refresh not run within its waiting period is queued again; a duplicate finds
  nothing stale and does nothing.
- [Somebody measures the queue by the length of the list `celery`] → Waiting refreshes are now in the list for
  priority 9. Nothing in the repository reads the length.
