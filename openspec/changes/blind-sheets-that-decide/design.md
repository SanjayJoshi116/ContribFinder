## Context

`write_issue_sheet` compares the stored `RecommendedIssue` rows ("before") with what the running code chooses now. `_sample` draws from three groups until 60 rows are reached. `read_grades` returns the mean per group. Counted on 2026-12-31 for the one local profile: 52 issues only before, 45 only now, 48 in both; no stored issue was closed, assigned or too old.

Simulated, grades 0 to 2, the old side with a mean of 1.0:

| Rows per side | New side | "Not lower" accepts | Interval says worse |
|---|---|---|---|
| 20 | equal | 52% | 2% |
| 20 | 0.2 lower | 24% | 13% |
| 20 | 0.4 lower | 6% | 39% |
| 30 | equal | 55% | 3% |
| 30 | 0.2 lower | 19% | 17% |
| 30 | 0.4 lower | 3% | 52% |

## Goals / Non-Goals

**Goals:** an answer that says when it does not know; rows that count; only differences the rules made.

**Non-Goals:** deciding for the owner what happens at "cannot tell"; a second judge; totals per rule.

## Decisions

**D1. An interval of the difference of means.** Each side is drawn again with replacement from its own grades, 10,000 times with a fixed seed, as in `bootstrap.paired`, but the sides are independent, so it is a second small function there. "Better" when the 95% interval lies above 0, "worse" when below, otherwise "cannot tell". With fewer than 10 grades on a side the answer is always "cannot tell".

**D2. No rows for issues both sides chose.** The judge learns nothing from their absence: the sheet never says which side a row is from. The key keeps two sides.

**D3. Whole projects are left out, not single issues.** When a stored issue was closed, another one moves up in its project and would count as "only now". A project is left out when one of its recommended issues is closed, locked, assigned or too old, or when any of its issues was analyzed after the list was made. "Not ready" and a changed analysis in memory are what the rules do, so they stay. If everything is left out the command says so and writes nothing.

**D4. No split by rule.** Of the 45 issues only chosen now, 36 have no changed analysis of their own: they moved up, or the main language matched them. A split would leave a few rows per rule, far below what D1 can decide.

**D5. The commands never overwrite a sheet.** The check of `issue_sheet` is used by `benchmark_sheet` too.

## Risks / Trade-offs

- ["Cannot tell" will be the usual answer] → That is the truth with one judge. The table shows what the present rule does instead.
- [The refresh analyzed many issues again] → They are left out and counted, so the owner sees that the sheet came too late.

## Open Questions

- What happens to the three rules of K-9 when the answer is "cannot tell"? The rule today is "not lower". Recommended: keep them unless the answer is "worse", because each has a reason of its own. The owner decides, before opening the key.
