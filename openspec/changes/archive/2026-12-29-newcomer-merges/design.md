## Context

The sample is the 100 last updated pull requests. GitHub adds `author_association` and the account type to each. Checked on 2026-12-29:

- `author_association` alone is not enough: members who hide their membership look like outsiders. One project shows 22 such merges by 8 people, of whom 2 have at most two merges.
- "At most two merges in the sample" does not prove that somebody is new. Compared with the full contributor lists of 9 projects, 7 of 80 counted people had more than 5 commits there, one of them 6,676. In busy projects the sample covers only a few days.

## Goals / Non-Goals

**Goals:** an honest hint whether people outside the team get in.

**Non-Goals:** exact numbers, or first contributions (a search per project).

## Decisions

**D1. The word is "occasional contributors", not "newcomers".** That is what the data shows.

**D2. Both conditions together:** no team role, and at most two merged pull requests in the whole sample, not only in the 90 days.

**D3. A nullable field on the snapshot**, next to `prs_merged_90d`. Null is unknown. The existing `prs_sample_capped` says whether "at least" belongs in front, so the API returns it too.

**D4. Counted in the client.** Accounts never leave the function that reads the answer.

**D5. A constant, not a setting, for "two".** It describes the fact's wording and is no weight.

## Risks / Trade-offs

- [The count looks low in very busy projects] → "At least" says so.
- [A 0 discourages users in small projects] → It is shown as a fact beside the number of merged pull requests, never as advice.
