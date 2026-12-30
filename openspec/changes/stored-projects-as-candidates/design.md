## Context

`load_repositories` and `rank_stored` rank any stored projects for a developer; the keyword search uses them. The discovery steps are queries, search, interactions, pool and analysis. The pool is ordered by best search rank. Stored data outside pools is mostly 2 to 3 months old.

## Goals / Non-Goals

**Goals:** use what is already known, in small numbers.

**Non-Goals:** replacing the search, or a second ranking.

## Decisions

**D1. Part of the pool step, before pruning.** A step of its own would change the stored steps, the progress texts and the status API for a second of work. The ranking runs before the job's write lock is taken; only the records are written under it. Records not renewed are pruned as usual. A candidate left without a record, whoever found it first, competes again in the next run (owner decision): otherwise a project that once missed the best 10 would leave the pool after its retention, however well it fits.

**D2. The place in this ranking is the search rank.** So the first ones compete in the pool order with the first results of each search, and there is no second order to maintain.

**D3. 10 per run, one limit.** It bounds the additional analyses too. The setting is `DISCOVERY_STORED_MATCHES`, with a system check for negative numbers.

**D4. At most 2,000 projects are loaded, the most recently pushed.** Measured 2026-12-30 on a migrated copy of the local database: of 377 eligible projects 168 pass the filters and are ranked, in 0.5 s (median) with 14 queries and a peak of 12 MB of Python memory. If the time grows with the number ranked, 2,000 would take about 6 s: measure again when a database comes near that. A constant with a `shortcut:` comment; beyond that, choose by shared languages and dependencies first.

**D5. The minimum score applies as in a generation**, so nothing enters the pool that could not be recommended.

**D6. Public data only.** A stored project may be there because another user searched for it. Nothing shows this: the source says only that ContribFinder knew the project.

**D7. The owner judges before release.** Up to 20 projects that would be added for one real profile and 20 of its current pool go on one blind sheet. The change ships when at least as many of the stored ones are judged relevant (1 or 2), as a share, minus 10 points. The ranking chose them, so its own score proves nothing.

## Risks / Trade-offs

- [The same well-known projects for everybody] → Few places, and the ranking is made per developer.
- [An old analysis flatters a project] → The activity is measured by its last push at the time of the run, and the analysis follows before the generation.
- [A small installation has little to offer] → Then nothing reaches the minimum score and nothing is added.
