## Context

`classify.difficulty` collects votes; a level wins with `min_votes` votes and no vote for another level. Four signals can vote beginner: label, short text, one technology, documentation.

## Goals / Non-Goals

**Goals:** "beginner" is a claim with evidence about the work.

**Non-Goals:** estimating more issues. Better evidence needs other data (P3 ideas or Phase 6).

## Decisions

**D1. One more condition for beginner instead of dropping the two signals.** Length and technology count still support a label, so "good first issue" plus a short text stays beginner. Dropping them would leave a label alone, which never decides.

**D2. Not configurable.** The thresholds stay settings; which signals are evidence is a rule. The startup checks on `min_votes` stay valid, since label, short text, one technology and documentation can still agree.

**D3. The other levels stay.** Intermediate already needs a label. Advanced from a long text with many technologies is a careful estimate, and it warns instead of inviting.

**D4. The list leaves the difficulty out, the issue page explains it.** The filter by difficulty stays.

## Risks / Trade-offs

- [Beginners see fewer issues marked for them] → The ones that stay are marked by the project or are documentation. `match-issues-by-content` brings in more of those.
- [An issue that loses its estimate scores a little lower] → It gets the neutral value; the blind sheet of `match-issues-by-content` covers the result.
