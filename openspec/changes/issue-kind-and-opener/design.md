## Context

`classify.contribution_type` takes the keyword earliest in the title. The client already tells the project's people from others with `TEAM` (owner, member, collaborator) for pull requests.

## Goals / Non-Goals

**Goals:** two facts from data that is already fetched.

**Non-Goals:** using either in the ranking; GitHub's issue types for the kind of work (6 of 27 projects use them, and they repeated ours).

## Decisions

**D1. Feature words last, not "earliest wins".** "Add tests for ..." and "[Feature] docs search" keep their type of today. So no issue loses the documentation type, which counts for the difficulty, and no score changes. An issue that is "unknown" today can only become "Feature".

**D2. Only at the start of the title.** "feature" and "support" inside a sentence say nothing about the kind of work. Symbols and brackets before the tag are skipped.

**D3. A boolean, `Issue.opened_by_project`,** default false. It is computed in `IssueData.from_api`, so the author never leaves the client.

**D4. One shared text** for both places in `features/recommendations/messages.ts`.

## Risks / Trade-offs

- ["Add" can start a documentation or test task without saying so] → It is a feature or an addition in the 23 titles found; the evidence names the word.
- [Older rows say nothing until the next refresh] → At most 6 hours for pooled projects.
