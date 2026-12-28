## Context

The services write their progress into the job's metadata after every unit, so that a retry can resume. The
status queries load the whole job, metadata included.

| Job | Step | Done | Total |
|---|---|---|---|
| sync | languages | `languages_done` | `repo_ids` |
| sync | dependencies | `dependencies_done` | `dependencies_ids` |
| sync | contributions | `contrib_done` | `contrib_plan` |
| discovery | search | `queries_done` + `queries_skipped` | `plan` |
| discovery | analysis | `analyzed` | `analysis_plan` |

Each is a list or an object, so its length is the count.

## Goals / Non-Goals

**Goals:** use what is stored; keep the metadata internal.

**Non-Goals:** new writes in the services; counts for the keyword search.

## Decisions

**D1. A pure function and one table.** `services/job_progress.py` holds the table above and
`step_progress(job)`, which returns `(done, total)` or None. It finds the running step from `steps`. The keys
stay next to nothing else that reads them, so a test runs a real sync and a real discovery and checks that the
function sees numbers: a renamed key would otherwise fail in silence.

- Alternative: the services write `progress` themselves. One more value to keep in step on every resume.

**D2. An object or null.** `progress: {done, total} | null` in `SyncJobSerializer`. Two flat fields would allow
half an answer.

**D3. `done` is capped at `total`.** `languages_done` can only hold chosen repositories today, but a count such as
"41 of 40" must not be possible after a later change.

**D4. The count sits outside the live regions.** The discovery card's text is `aria-live="polite"` and would be
read out every 3 seconds. The count is its own element after it. The step list is no live region.

**D5. The words come from the step.** The card maps `search` to "searches done" and `analysis` to "projects
checked"; the step list already names its step.

## Risks / Trade-offs

- [A repository deleted meanwhile is never counted, so a step can end at 39 of 40] → The step then turns to
  "Done"; nothing waits for the total.
- [Contributions show 20 of 20 while older ones are looked up again] → At most as many requests again, and
  the step still says "In progress".
