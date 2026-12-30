## Context

`match_issues` scores a repository's eligible issues, keeps the best five and derives from those five both what is shown (`IssueMatch.issues`) and the signals `issue_fit` and `difficulty_fit`, which are part of the project's score. Only the five are stored (`RecommendedIssue`), so a replacement needs a new matching. An issue row is deleted when GitHub's open issues, as fetched, no longer contain it, and gets a new id if it returns.

## Goals / Non-Goals

**Goals:** one unwanted issue disappears, everything about the project's rank stays as it was.

**Non-Goals:** reasons for hiding an issue; hiding from the lists directly; hiding issues of search results or saved projects; learning from it.

## Decisions

**D1. `feedback.DismissedIssue`: user, repository, issue number, time;** unique per user, repository and number. Keyed by number and not by the issue row, which may be deleted and created again. Deleted by `delete_github_data` and with its repository; it does not keep a shared repository alive, because the recommendation does that.

**D2. `match_issues` computes the signals' values from all relevant issues, as now, and shows the best five that are not hidden.** `DeveloperFeatures` carries the hidden pairs of repository and number, loaded in `load_developer`, so the generation, the keyword search and the saved projects follow the same rule without a new parameter. Benchmark developers have none, so baselines do not move.
Alternative: leave hidden issues out before the matching. The project's score would change, which feedback must never do.

**D3. The signals' evidence describes the shown issues,** because the reasons are written from it: a card that says "3 open issues mention technologies you use" must lead to three. When no shown issue is left, the evidence is empty and the reason is omitted, as for every signal without evidence; the value stays. `total` ("5 of 12 matching issues") leaves hidden ones out.

**D4. `POST /issues/{id}/dismiss`** is allowed for an issue that `GET /issues/{id}` would return, else 404. In one transaction, in the order of `services/locks.py` (hidden issues belong to the level of dismissals and saves): store the hidden issue, record the event, delete the `RecommendedIssue` rows of the user. Then it starts a generation, as `restore` does, which moves the next issue up. A generation that was already running may bring the issue back until the one that follows it has finished, usually a second.
**`DELETE /issues/{id}/dismiss`** removes the hidden issue, records the event and starts a generation. It answers 204 also when nothing was hidden, so it tells nothing about other users' issues.

**D5. Actions `dismissed_issue` and `undismissed_issue`,** with the snapshot of the recommendation and the issue. They are neither positive nor decisive in the feedback report, which asks about projects; they only appear in its action counts.

**D6. The control is on the issue page, "Hide this issue",** because the user decides there after reading. Afterwards the app goes to the relevant issues of the project page, where "Hidden issues (1)" holds the issue with "Show again". That is the undo, without a time limit or a second kind of notice. The recommendation detail returns `hidden_issues` (id, number, title) of those that are still open.
Alternative: a button on every list entry with a timed notice. Faster for many issues, but a second undo mechanism; it can follow if hiding is used.

## Risks / Trade-offs

- [All shown issues are hidden and none is left] → The project stays recommended at the same place and says that no other matching issue was found. Someone who does not want the project can hide it.
- [Hiding from the issue list leads to the project page] → Going back in the browser returns to the list with its filters.
- [A hidden issue is still listed in the results of the last keyword search or on the saved page] → Those lists are renewed by the next search and the next generation.
- [A generation fails after hiding] → The issue stays hidden; its place stays empty until the next one.

## Migration Plan

One new table, and new values of `action` (no database constraint on it). The reverse drops the table; events with the new actions stay and are only counted.
