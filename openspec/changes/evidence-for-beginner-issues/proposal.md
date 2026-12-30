## Why

An issue is estimated as "beginner" when two signals agree, and a short text that names one technology is already enough. 38 of the 72 beginner estimates among 738 issues rest on that alone, among them a rate limit timeout and a change for Python 3.15. A short report says nothing about how hard the work is.

## What Changes

- "Beginner" needs a label that says so or documentation work among the agreeing signals.
- The list of relevant issues on the project page shows a difficulty only when one was estimated, instead of repeating "Not enough evidence". The issue page keeps that sentence.

This changes which issues users are recommended, because the difficulty is part of an issue's score.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `issue-analysis`: when an issue is estimated as beginner.
- `recommendations-view`: the difficulty in the list of relevant issues.

## Impact

- Backend: `services/issues/classify.py`.
- Frontend: `RelevantIssues.tsx`.
- No API change, no migration, no new setting.
- Fewer estimates: of the 100 recommended issues 8 instead of 27 would be called beginner, so the "Beginner" filter finds fewer projects.
- Order: after `match-issues-by-content`; accepted and released with it.
