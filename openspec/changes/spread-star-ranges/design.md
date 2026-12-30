## Context

Asked on 2026-12-29 (30 results each, usual qualifiers). Medians:

| Stars asked for | Searches | Stars found | Open issues | With a license |
|---|---|---|---|---|
| 272 to 999 | Python, Django, AI, "typescript" | 860 to 995 | 10 to 24 | 29 to 30 of 30 |
| 74 to 271 | TypeScript, PostgreSQL, data engineering | 172 to 271 | 6 to 9 | 27 to 28 of 30 |
| 20 to 73 | Django, web, data engineering | 39 to 70 | 2 to 5 | 25 to 29 of 30 |

Results always come from the top of the range. A run deletes discovery records it did not find again, and the full pool keeps the best search ranks.

## Goals / Non-Goals

**Goals:** other projects for the same budget.

**Non-Goals:** changing bands, shares or the budget; the lowest range, whose projects have few open issues.

## Decisions

**D1. A lower ceiling, not a separate range.** With 20 to 271 a broad search returns projects near 271, and a narrow topic still fills up from below. A range such as 74 to 271 would leave narrow topics with few results. No floor is needed for the same reason.

**D2. Two thirds on a logarithmic scale.** It gives 271 and 4,641 for the common bands, where projects still have a median of 6 to 9 open issues. The middle (141) comes too close to the range with few.

**D3. By place in the plan, not by run.** Ranges that change from run to run would lose the finds of the previous run first, since their records are removed.

**D4. The strongest language keeps the full band by the rule itself**, and with the default split (2 language, 4 skill, 3 interest searches) so do the strongest skill and interest. No setting: a second value would need its own check and nobody has asked for it.

**D5. `PlannedQuery` gets `lowered`** with the default false, so plans stored by a running job still load. The key and the core stay.

**D6. The owner judges before release.** For one real profile both plans are run, the finds of each are filtered as usual, 20 of each are taken at random, and all 40 are judged blind with the judging sheet's scale. The change ships when the lowered searches have at least as many projects judged relevant (1 or 2) as the full ones, minus 2 of 20. One person and one profile make this an indication, not proof.

## Risks / Trade-offs

- [Even queries lose the well-known projects of their topic] → Odd queries and the upper band still find many of them.
- [More stored projects need an analysis] → The cap per run stays.
- [One more or one less query shifts all later ceilings] → Accepted: records are removed and found anew as with every changed plan.
