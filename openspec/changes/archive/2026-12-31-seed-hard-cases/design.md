## Context

The seed builds real rows and runs the real analysis and ranking. `check-every-page-in-browser` opens every page with one seeded user and checks width, heading, accessibility and errors.

## Goals / Non-Goals

**Goals:** the existing checks see difficult data; no new kind of check.

**Non-Goals:** every state of every job (component tests cover their texts, one by one: rejected access, a job that waits for a worker, a stalled job, everything hidden); comparing pictures.

## Decisions

**D1. Awkward projects belong to one user, `e2e-awkward`.** The other tests name projects and count cards, so their pool stays as it is. Five projects are enough, each with several difficulties:

| Project | Difficulties |
|---|---|
| 1 | owner and name as long as GitHub allows (39 and 100 characters, no hyphen), 20 topics of 50 characters, an issue title with one word of 200 |
| 2 | no description, no topics, unknown activity (without a license it would not be recommended) |
| 3 | Chinese issue title and description, emoji |
| 4 | Arabic description and issue title (right to left) |
| 5 | description of 350 characters with a long address in it, issue title of 256 characters in many words |

Project 1 is also saved, and one more project whose name was released is hidden, so the page of saved and hidden projects shows both.

**D2. Three states:** `e2e-sync-failed` (first sync failed, no data), `e2e-waiting` (full data, a sync that waits for GitHub's limit until in an hour), `e2e-nothing-found` (everything finished, no project). Rows are enough: nothing recovers or repeats jobs in these tests, because there is no scheduler.

**D3. All four users are only read**, so one session each serves every attempt. The checks run on the pages where the data shows: dashboard, project, issue, issues, saved for `e2e-awkward`; dashboard or onboarding for the states. One expected text per state proves that the state is really shown.

**D4. What is found is fixed here** when it is a matter of a class or two, and otherwise written to `Bug_Backlog.md` with the project taken out of the checks and the reason beside it.

## Risks / Trade-offs

- [Reasons and labels of awkward projects change with the ranking] → No test names them.
- [A text cut off with "…" passes all checks] → Right: it is a decision of the design, not a mistake.
