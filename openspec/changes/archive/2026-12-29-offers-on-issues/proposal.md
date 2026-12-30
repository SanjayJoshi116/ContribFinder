## Why

In at least 6 of 22 recommended issues with comments, somebody from outside the project had written "I'd like to work on this" or similar. There is no assignee and often no pull request yet, so the user finds out only after reading the comments on GitHub, or not at all, and two people do the same work.

## What Changes

- Relevant issues say when somebody offered to work on them: "Somebody offered to work on this on 16 Dec 2026".
- The recent issue comments of a project are read with one request together with its issues. Only issue numbers and dates are stored, never a comment or its author.

Not included: hiding such issues or ranking them lower. Many offers come to nothing.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `issue-ingestion`: offers in recent comments.
- `issue-matching`: the note on the issue detail endpoint and page.
- `recommendations-view`: the note in the list of relevant issues.

## Impact

- Backend: `services/github/client.py`, `services/issues/` (a parser), `services/repositories/analysis.py`, one field on `Repository` (one migration), serializers, `check_github_api`.
- API: `offered_at` for relevant issues and in the issue detail (additive); generated types.
- GitHub: at most one request per project and issue refresh, and none when no commented issue changed.
- Measured: one request per project finds four of the six known offers and three more (`design.md`, D2).
- Order: after `issues-with-open-pull-requests`, whose note it stands next to.
