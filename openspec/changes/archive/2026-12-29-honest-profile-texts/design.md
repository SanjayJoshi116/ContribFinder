## Context

`WELL_EVIDENCED` (0.5) decides today which skills count for the experience level. One repository in a language gives 0.50, one dependency 0.60, one topic 0.30, a README mention 0.20. In the one real profile stored, all named frameworks are far above 0.5, and 3 of 36 skills have not been seen for a year; the summary rule matters for small profiles.

`first_observed_at` is written by every analysis and read by nothing outside tests. `implies_interests` was kept in Phase 3 for Phase 5, which did not use it.

## Goals / Non-Goals

**Goals:** texts that match the data.

**Non-Goals:**
- Showing the level itself: decided against in the specification.
- Lowering the confidence of old skills (time decay, `ideas.md` §1).

## Decisions

1. **Reuse `WELL_EVIDENCED`** for the summary. A second number would need its own reason. When nothing reaches it, the existing "Not enough public activity" text applies.
2. **"Last seen 2023" is worked out in the browser** from the evidence dates the API already sends, without README evidence, whose date is that of the sync. Only the year is shown: a repository's last push is not the day the skill was used.
3. **A migration drops the column**; its reverse adds it empty, and the next analysis of the older version would fill it.

## Risks / Trade-offs

- [A user with only weak evidence loses their summary sentence] → The text then says that too little was found, which is true.
- [Dropping a column while an old worker still runs makes its analysis fail] → The README asks to stop the app before an update; a job that fails keeps the old profile.
