## Context

`UserRepository` has one row per user, repository and relation (owner or contributor), and `counts_for_profile` on each. Only owner links use it today. `leave_out` stores the complete set of left-out own repositories under the job locks and starts one analysis (`analyze_new_choice`), which also covers a sync or an analysis that is already running. The sync updates contributor links with `update_or_create` and does not touch the field, so a choice survives.

## Goals / Non-Goals

**Goals:** the same choice, rules and safety for contributed projects as for own repositories.

**Non-Goals:**
- Hiding a single skill or interest (`hide-skills-and-interests`).
- Fewer GitHub requests: the sync still reads left-out projects, so counting one again needs no new sync.
- Removing the project from the candidate pool: hiding a recommendation does that.

## Decisions

1. **An endpoint pair of its own** instead of more ids in `PUT /profile/repositories/excluded`. That request replaces the complete set, so an older client that does not know contributed projects would silently count them all again.
2. **`leave_out` takes the relation**; locks, comparison and the analysis stay one code path. The error for a foreign id covers both.
3. **Forks are not listed.** Contributions to forks never count, so there is nothing to choose.
4. **One choosing component** for both lists: draft, Save, Cancel and the error text move out of `RepositoryList` and are used twice. Each list has its own accessible name.
5. **The query key `['profile', 'contributions']` belongs to the `github` data area**: a sync changes the list.

## Risks / Trade-offs

- [A project that GitHub stops listing loses its link, and the choice with it] → As for own repositories. Contributions are kept after GitHub stops listing them, so this is rare.
- [Leaving out many projects can lower the experience level] → Same rule as for own repositories, and the user can undo it.
- [`pull-request-language-evidence` changes the same query in `analysis.py`] → Apply that change first; the filter is one line.
