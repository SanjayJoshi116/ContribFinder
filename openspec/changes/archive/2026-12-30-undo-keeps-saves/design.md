## Context

`feedback.dismiss` deletes the `SavedRepository` row and records `dismissed` and `unsaved`. `feedback.restore` deletes the `DismissedRepository` row, records `undismissed` and starts a generation, which creates the recommendation again with `first_recommended_at = now`. The report settles events per user and repository: `unsaved` takes back the latest save, `undismissed` the latest dismissal.

## Goals / Non-Goals

**Goals:** Undo and a late Restore follow the same rule and leave the state from before the hiding.

**Non-Goals:** showing in the hidden list that a project was saved; an undo notice on the saved page; restoring a recommendation without a generation.

## Decisions

**D1. `DismissedRepository.saved_at` (null)** is set when the dismissal removes a save. `restore` creates the save again with that time, so it returns to its old place in the list. `SavedRepository.saved_at` changes from `auto_now_add` to `default=timezone.now`, because `auto_now_add` overwrites a given time. The stored match is not copied: the generation that every restore starts writes it. Until then the entry says "Not in your current recommendations", which is true.

**D2. `restore` also records a `saved` event, as a copy of the user's latest `saved` event of that repository** (new time, same label, rank and configuration version), after `undismissed`. The `unsaved` event of the hiding took that save out of the report, and this puts it back at the place where the user decided. An event built from today's state would have no rank and count nowhere. The row is copied as a whole, so fields added later come along. Without an earlier event, one without a recommendation is recorded.
Alternative: no longer record `unsaved` when hiding. The report would need no new event, but a saved project hidden from the search page, whose events name no configuration, would stay counted as liked.

**D3. New recommendations of a repository the user has restored get `first_recommended_at` null,** which already means "never shown as new". `_persist` reads the repositories of the user's `undismissed` events in one query, only for rows it creates. No extra column, and it also holds for entries hidden before this change. Feedback decides the mark only, never score or order.
Alternative: keep the first time on the hidden entry. It is gone by the time the generation runs, so it would have to be stored a second time.

**D4. "Remove" asks first only when the entry has no recommendation.** The others can be saved again with one click in the list. `ConfirmDelete` of the account page moves to `components/` and takes the look of its trigger as a parameter.
Alternative: an undo. It needs an endpoint that saves a repository that is neither recommended nor a search result, for one button.

**D5. `useRestore` also fetches the saved list again.**

## Risks / Trade-offs

- [A project that really was new loses its mark when the user hides and restores it] → The user has just seen it.
- [A generation is running when the user restores] → It is followed by another one, as for every restore today.
- [Entries hidden before the migration] → Restored without a save, as today.

## Migration Plan

One nullable column and a changed default; the reverse drops the column. No backfill.
