## Context

`stored-projects-as-candidates` D7 asks for up to 20 stored projects that would be added and 20 of the current pool. `spread-star-ranges` D6 asks for 20 finds of the full and 20 of the lowered plan, filtered as usual, without writing to the pool. Both accept by a share of relevant projects (graded 1 or 2) with a margin. `_stored_matches` uses the job only to stop when it is cancelled. Every second query of a plan has a lowered ceiling: with 9 queries in 2 bands that is 8 searches.

## Goals / Non-Goals

**Goals:** close K-8 with two commands and an hour of judging.

**Non-Goals:** a comparison of any two lists from files (nothing asks for it yet); showing search plans (module `discovery`, "Try a plan without storing anything"); changing the pool.

## Decisions

**D1. Two named comparisons.** `--compare stored` and `--compare ceilings`. Each is a function that returns two groups of projects; sampling, sheet, key and evaluation are shared. A third comparison is one more function.

**D2. Stored: the function of the discovery itself**, with a limit of 20 instead of 10. The other group is 20 random candidates of the pool that another source found.

**D3. Ceilings: only the searches that differ.** Queries with the full ceiling are the same in both plans. The 8 lowered ones are asked with both ceilings. A project found by both is left out. The usual `prefilter` applies, and the check for lists where the project is stored. Nothing is stored, also not in a job; the search answers may enter the cache for conditional requests, as any answer does.

**D4. The same facts for every row, or none.** Unstored finds have no activity and no contribution files, and a gap would show the group. So the sheet has name, link, description, main language and topics only.

**D5. Evaluation:** the share of relevant projects per group, their difference with the interval and the answer of `blind-sheets-that-decide`, and whether the margin of the change's design is met. The command prints both; the owner decides.

**D6. The groups are called "A" and "B" in the key** next to their meaning, so that an open key does not explain itself at first sight. The sheet and the key go to the gitignored `judging/`.

## Risks / Trade-offs

- [20 per group is little] → Same limit as for issues: usually "cannot tell". `--rows` allows more, up to 40 per group.
- [Judging the ceilings costs search requests] → About 16 of the 30 allowed per minute; the client waits when GitHub asks for it.
- [One profile] → As the designs say: an indication, not proof.
