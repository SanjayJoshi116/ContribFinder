## Context

`backlog.pooled()` decides for marking, queuing and released names; `queue_batch` adds the rule that a user of the pool can have a session. The discovery service caps by `pool_order` and plans analyses without looking at `DismissedRepository`. Recommendations already leave dismissed projects out.

## Goals / Non-Goals

**Goals:** spend requests on what users see.

**Non-Goals:** the freshness run of recommendations; a saved project needs no generation.

## Decisions

**D1. Two rules in `backlog.py`.** `pooled()` becomes "in a pool or saved" and stays the rule for marking stale and for released names. The rule for queuing becomes "in the pool of a user with a session who has not dismissed it, or saved by a user with a session". Both use `Exists`, so rows can still be locked.

**D2. Dismissed projects are marked stale but not queued**, exactly like those of idle users. Restoring needs no extra step.

**D3. The discovery service leaves dismissed candidates out** when it counts and cuts the pool, records its size and plans the analysis, through one queryset helper. The removal of non-code projects and expired candidates still covers all rows.

**D4. A dismissal during a run is not chased.** The plan is fixed when the analysis starts; at worst one project is analyzed for nothing.

## Risks / Trade-offs

- [A user saves hundreds of projects] → Refreshes go through the same batch, oldest first, with the application's credentials.
- [The table holds more rows than the cap] → Only by the number of dismissed ones, and retention removes them after 30 days without a find.
