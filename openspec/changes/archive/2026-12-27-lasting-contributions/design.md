## Context

`_step_contributions` builds a plan of at most `GITHUB_CONTRIB_MAX_REPOS` repositories, stores them,
and deletes every contributor link outside the plan except unreadable ones (GHS-6). Skills use
whether a repository has pushes, not how many; experience counts contributed repositories and merged
pull requests. GitHub's documentation gives 30 days and 300 events (checked 2026-12-26).

## Goals / Non-Goals

**Goals:** evidence that does not expire with GitHub's window; still only public, still deletable.

**Non-Goals:** contributions from before the first sync; time decay of old evidence (§1 in
`ideas.md`); a history of pushes.

## Decisions

**D1. What is missing from the plan is judged by its kind.** For a stored link outside the plan:

| Link has | Pull request search | Result |
|---|---|---|
| pushes | any | kept |
| pull requests only | cut off, or the plan was capped | kept |
| pull requests only | complete | removed, as today |

**D2. Counts take the maximum.** `push_count` always; `merged_pr_count` only when the search was cut
off, because a complete search is the truth. The latest time wins. Adding would need to remember each
push to avoid counting it in two syncs, and nothing uses the exact number.

**D3. Kept links are re-checked by GitHub ID,** at most `GITHUB_CONTRIB_MAX_REPOS` per sync, those with
the oldest metadata first. A 404 removes the link; a repository now owned by the user does too. The
answer and one languages request also refresh the stored metadata, as for contributed repositories in
the plan: metadata counts as fresh only together with the languages. Any other `SKIPPABLE` error keeps the link. These requests
are usually answered with 304. A repository that turns private answers 404 to this app, which has no
scopes, so private work leaves the profile within a few syncs.

**D4. The re-check records its progress** (`contrib_checked`, `contrib_gone`, by repository), so a
retried job does not repeat it. Not in `contrib_done`: that holds the plan and feeds the sync summary.

**D5. No new model.** The link already has both counts and `last_contributed_at`.

## Risks / Trade-offs

- [Old work weighs as much as new] → Already true for pull requests. Time decay is a separate idea.
- [More `previously_interacted` candidates] → Such repositories pass the same filters, including the
  180 days since the last push.
- [Somebody wants a contribution gone] → "Delete GitHub data" removes it; a repository that is still
  listed comes back, as today.
- [Evidence texts change] → Reasons and the sample page do not contain them; run the sample test.

**D6. Only stale repositories are re-checked:** those whose metadata is older than its age in
`REPO_STALE_AFTER` (12 hours), whoever read it. A repository that turned private leaves the profile at
the first sync after that.
