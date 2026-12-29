## Context

See proposal.md for the motivation. Already there since v0.12.84: `PullRequestRef.number`, `GitHubClient.list_pull_request_files` (paths and whether the list was cut off, at most 3 pages) and the map from files to languages (`EXTENSIONS`, `NAMES`, `file_skills` in `services/profiling/pull_request_languages.py`, kept complete by a test).

Constraints:
- `_plan_contributions` keeps counts only, in the job's metadata; contributor links are written at the end of the step.
- The contributions step is optional: when GitHub refuses for good, it is skipped and the profile is built from what is stored.
- `pull_request_languages.py` imports from `services/github/sync.py`, so the sync cannot import from it.
- `merged_pr_count` can be larger than the number of pull requests known by number: a search cut off by a limit keeps the larger stored count.

## Goals / Non-Goals

**Goals:** correct language evidence at a bounded cost per sync, with a failure never losing evidence or contributions.

**Non-Goals:**
- Files of pushes, line counts, or how large a change was.
- Evidence for languages below the project's share rule, even when a pull request touched them.
- Topics and frameworks: file names say nothing about them.
- The experience signal "merged external pull requests", which keeps counting all of them.

## Decisions

**D1. A JSON field on `UserRepository`, no new table.** `merged_pr_files`: pull request number → sorted list of file kinds, or `null` when GitHub's list was incomplete. The data is only read together with its link and is deleted with it. A table with a row per pull request would need its own deletion, privacy and admin handling and would never be queried alone. This is raw input; the evidence itself stays relational.

**D2. Store kinds of file, not languages and not names.** A kind is the lower-case extension, or a known name without a telling one (`dockerfile`, `gemfile`). Anything that does not look like an extension is dropped, so no part of a file name is kept. The analysis maps kinds to languages, so a changed catalog needs a re-analysis and no request.

**D3. The file map moves to its own module** (`services/profiling/file_languages.py`), used by the sync, the evidence and the measurement command. Needed because of the import direction above, and it keeps one map.

**D4. Links first, files second.** The step writes the contributor links as today, then reads files, newest pull requests first within each project and projects in the plan's order, and saves after each pull request under `job_write`. A failure in between leaves complete contributions with some pull requests unread.
- One pull request that cannot be read (`SKIPPABLE`) stays unread and is asked again by the next sync.
- Rate limits and transient errors go through the job's retries as today. When they are used up, the step counts as unfinished, so the page says so and a refresh is possible at once.
- An incomplete list is stored as `null` and never asked again: it would be incomplete again.

**D5. At most `GITHUB_CONTRIB_MAX_FILE_READS` pull requests per sync, default 50.** At the measured 0.8 s a request that is about 40 s. Reading all 200 (`GITHUB_CONTRIB_MAX_PRS`) would add about 2.5 minutes while a new user waits. The number read is kept in the job's metadata, so a retry continues the count. Alternative: a separate background job after the sync. It would hide the wait, but adds a job type and a second analysis, for a wait that is already bounded.

**D6. Counting.** For each language of the project that passes the share rule:

```
unread = max(0, merged_pr_count - pull requests with a complete list)
count  = pull requests with a complete list that touched it + unread
```

`count` replaces the project's total for `pull_request` and `repeated_contribution` evidence; 0 gives none. With `unread` = 0 the detail names the language's files; otherwise it is today's text, because the sentence would not be known to be true. A kind that belongs to several languages (`h`) touches each of them.

**D7. Keeping the stored numbers in step with the count.** After a complete search, numbers the search no longer returns are removed. After a search that was cut off they stay. Links whose count is set to 0 lose their numbers. Two names of one repository join their numbers.

**D8. The measurement command stays.** It measures against the project's languages, which is the number needed to judge the rule again. Only the wording of its requirement changes, because "the rule of the evidence" now means something else.

**D9. Release decision** as in `contributed-topic-evidence` D5: the benchmark starts from finished skills and cannot see this, so stored profiles are compared before and after and the owner decides.

## Risks / Trade-offs

- [A user with many pull requests sees confidence fall over several refreshes, as more are read] → Newest first, so the first refresh covers what matters most; 50 is more than most users have.
- [A language with an unusual extension looks untouched] → The map covers every catalog language (existing test); the measurement command lists unknown extensions.
- [Contribution progress stays at "20 of 20" while files are read] → Accepted: at most about 40 s. Progress counts projects.
- [The first sync gets up to about 40 s longer] → Bounded by D5 and configurable.

## Migration Plan

1. Deploy with the migration: one new field, default empty. Every stored pull request starts as unread, so nothing changes until a user's next sync.
2. No re-analysis is needed: each sync ends with one.

Rollback: deploy the previous version, reverse the migration, and run `reanalyze_profiles`.
