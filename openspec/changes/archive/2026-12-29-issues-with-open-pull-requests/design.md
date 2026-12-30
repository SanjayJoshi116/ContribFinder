## Context

`recent_pull_requests` reads the 100 last updated pull requests (`state=all`) once a day per project and keeps three numbers. The issues are replaced every 6 hours by a different part of the analysis.

## Goals / Non-Goals

**Goals:** tell the user before the click, with the data at hand.

**Non-Goals:** completeness. Older pull requests and links made in GitHub's sidebar are not seen.

## Decisions

**D1. Stored on the repository, not on the issue.** `Repository.issue_pull_requests` is a JSON object, issue number to time. The issue rows are replaced four times as often as the pull requests are read, so a field there would be lost. A table would bring joins for a value read only by number.

**D2. A pure parser in `services/issues/`.** Input: title, description, full name of the repository; output: numbers. It uses `strip_html_comments` and `strip_code_fences`. The client only calls it, so no text leaves the client. At most 20 numbers count per pull request, so one text cannot fill the row.

**D3. Closing keywords only.** They are GitHub's own rule for "this will close the issue". Bare references are mostly discussion.

**D4. Null means "none seen".** The page therefore never says that nobody works on an issue.

**D5. The user's own pull request is not left out.** The sentence is still true, and the author is deliberately not stored.

**D6. The serializers read the numbers from the already loaded repository** (`recommendation.repository`, `issue.repository`), so the number of queries stays the same.

## Risks / Trade-offs

- [The pull request was merged or closed within the last day] → The date is shown, and the issue itself leaves the list within 6 hours when it was closed.
- [A quiet old pull request scares the user off] → The date shows that it is old; only 2 of the 27 were quiet for more than 180 days.
