## Context

A generation updates the recommendations that stay and creates only the new ones, so a row's creation is the
moment a project entered the list. `generated_at` is set on every generation and cannot serve. Generations also
run without a refresh: after a restored project, and in the background when repository data changed.

The status queries poll through `refetchInterval`. React Query pauses that in a hidden tab, so today nothing in
the page changes until the user comes back.

## Goals / Non-Goals

**Goals:** say what is new from stored facts; tell a user in another tab that it is done.

**Non-Goals:** a record of what the user has seen; anything outside the open page.

## Decisions

**D1. `Recommendation.first_recommended_at`, nullable.** Set to the generation's own time when a row is created,
never on an update. Rows from before stay null and are never new. `auto_now_add` would fill existing rows with
the time of the migration.

**D2. Compared with the last completed sync, when read.** A flag or a count stored by the generation would be
overwritten by the next one, and background generations are frequent. The condition is an annotation in
`_user_recommendations`, from two facts about the user's jobs: the start of the last completed sync, and whether
a generation completed before it. The second one covers the first run, also when it took several syncs to get
to the first generation. Both use the index on user and job type and do not depend on the page size.

- Alternative: "new since your last visit". Needs a stored visit and marks everything as seen on a mere reload.

**D3. A text badge next to the match label.** The word carries the meaning, not the color. It must read apart from
the match label, so it is its own element. The redesign (`ideas.md` §18) restyles it.

**D4. Poll slowly in a hidden tab.** One shared helper gives the interval: the present one when visible, 15 seconds
when hidden, none without an active job; with `refetchIntervalInBackground` on the sync, discovery and
recommendation statuses. Browsers slow down timers in hidden tabs to about one a minute, which is good enough.
The search page is not part of the pipeline and stays as it is.

**D5. `document.title` in an effect.** React would add a second `<title>` element next to the one in
`index.html`, and browsers use the first. The hook reads the three statuses it is given by the page, sets the
title only while `document.hidden`, and restores it on `visibilitychange` and on unmount.

**D6. "Ready" needs proof.** Between two stages a status can be seen without an active job. The title says ready
only when no job is active and the newest generation is COMPLETED and was created after the newest sync, analysis
and discovery: an analysis can also run on its own, after a changed choice of repositories. It does not remember that work was going on, so the move from onboarding to the dashboard loses nothing. A hidden
tab that was idle all along would also qualify, so the hook starts only once an active job was seen in this
tab; that mark is kept in the module, not in the component, and is cleared when the tab is visible and idle.

## Risks / Trade-offs

- [A project at the end of the list drops out and comes back, and is new each time] → Accepted; it did enter the
  list again. The same holds for a restored project.
- [Between the end of a sync and its generation nothing is marked] → A few minutes in which the old marks are gone
  and the new ones not there yet. The old ones are outdated then anyway.
- [A job that never ends keeps a hidden tab polling] → At most 4 small requests a minute per status, of 300
  allowed.

- [A failed poll in a hidden tab is repeated only once the tab is visible: React Query pauses retries there] → The
  title then stays as it was until the user returns.

## Migration Plan

`recommendations.0007` adds the column and is reversible. An old worker creates rows without the time during an
update: they are not marked.
