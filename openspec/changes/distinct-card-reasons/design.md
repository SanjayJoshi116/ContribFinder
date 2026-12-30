## Context

Reasons are stored in the order of their contribution, and `MatchSummary` cuts the list after three. It is used by the recommendation card, the search result and the sample page. Each reason has a `type`; there is at most one per type.

## Goals / Non-Goals

**Goals:** three statements per card that say different things, from the reasons that exist.

**Non-Goals:** new reasons, a new card layout (§18 of `ideas.md`), a change of the order on the project page or of the first reason in the saved list.

## Decisions

**D1. The choice is a pure function in the frontend, `cardReasons(reasons)`.** It is about display, and the project page needs the full list anyway. A flag from the API would add a field for a rule that only the card uses.

**D2. The rule.**
1. the first reason, in stored order, of the types `skill`, `language`, `framework`, `interest`;
2. `issue_availability`;
3. `interest`, `framework`, `openness`, in this order;
4. everything else in stored order,

each type once, until there are three. Tried on the 40 stored lists, the most common combination falls from 22 to 12 cards. With framework before interest it would be 14: a framework is usually named in the skill reason already.

**D3. The issue reason carries the link.** It starts with the number of issues, the same number the footer shows. `MatchSummary` takes an optional `issuesLink` (target and navigation state) and wraps that one text; without it (search results, sample) the text stays plain. The footer's count is shown only when no issue reason is chosen, which happens when a configuration gives the issues no weight. Keeping both was the alternative: it repeats the number on every card, which is what this change removes.

**D4. HTML and CSS are left out of the text, not of the evidence.** `_skill` and the "also uses" part of `_language` skip `taxonomy.MARKUP` when another shown technology is left. `detail` keeps every item, so nothing about the scoring is hidden. A learning goal is always named. Leaving them out of the signal would change the ranking and need the benchmark.

## Risks / Trade-offs

- [The main language is no longer on every card as a sentence] → It is in the skill reason and among the highlighted technologies.
- [Stored texts change only with the next generation] → Harmless mix for a few hours; no migration.
- [Browser tests find the link by "relevant issues"] → Updated in the same change.
