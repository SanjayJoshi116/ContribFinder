## Why

Projects say with labels that an issue cannot be started yet: "blocked", "in progress", "needs triage", "needs info". Of 232 projects with stored issues 16 use "stale", 14 "needs triage", 7 "blocked" and 7 "in progress". ContribFinder ignores these labels. Some recommended issues are also collections of tasks: three of 100 have GitHub's own type "Epic".

## What Changes

- Issues that are blocked, already in progress, rejected or a collection of tasks are not recommended.
- Issues that still wait for triage, information or a decision, or that are marked stale, are not recommended either, unless the project invites contributors with "good first issue" or "help wanted".
- GitHub's issue type is stored to recognize an "Epic".

"question" is not such a label: the same issue can be a good first one. This changes which issues users are recommended.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `issue-ingestion`: GitHub's issue type.
- `issue-matching`: which issues are eligible.

## Impact

- Backend: `services/issues/labels.py`, `services/matching/issues.py`, `services/github/client.py`, one field on `Issue` (one migration).
- GitHub: no additional request; the type is in the answer already fetched.
- No API or frontend change.
- Order: after `match-issues-by-content`, which brings more labeled issues in, some of them blocked or in progress. Accepted and released with it.
