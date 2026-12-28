## Context

`UserRepository` links with relation `contributor` hold the counts of merged pull requests and pushes. The
discovery adds these repositories to the pool with the source `previously_interacted`. Both lists are read from
stored data, and tests hold their query counts constant.

## Goals / Non-Goals

**Goals:** say a fact that is already stored, where the user decides about a project.

**Non-Goals:** ranking; a list of contributions (GitHub has it).

## Decisions

**D1. The contributor link, not the candidate's source.** A saved project need not be a candidate any more, and the
link is what the skill evidence is built from.

**D2. A yes or no, no number.** The stored count can be too low: a search cut off at `GITHUB_CONTRIB_MAX_PRS`, or
a project beyond the `GITHUB_CONTRIB_MAX_REPOS` that one sync reads, keeps an older count. "4 merged pull requests"
could therefore be wrong, while "You contributed here before" is not.

- Alternative: "at least 4". Needs the cut-off stored per link, for a detail the profile already shows.

**D3. A link with both counts at 0 or empty does not count.** A complete search that no longer finds a pull request
sets its count to 0 and keeps the link; the skill evidence ignores such a link too.

**D4. One helper in `repositories/queries.py`.** It returns the `Exists` for a user and an outer repository, next to
`owned_by`. `_user_recommendations` and the saved list annotate it, as `saved` and `is_new` are. A subquery in the
same statement, so the number of queries does not change.

**D5. A line of text, not a badge.** The card already has the match label and "New". Both can be true together: the
project is new in the list and known to the user. The same small component is used in the three places.

## Risks / Trade-offs

- [A contribution made after the last sync is not shown] → True of all GitHub data; the next refresh adds it.
- [After a sync whose discovery failed, an open page shows the old value until it is loaded again: contributions are
  not part of the `recommendations` data version] → Accepted. After every complete refresh the generation renews both
  lists.
