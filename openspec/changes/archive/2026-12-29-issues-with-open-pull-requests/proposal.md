## Why

27 of 100 recommended issues are already named by an open pull request of the same project ("fixes #123"), and 17 of those pull requests changed within the last 30 days. The user learns this only on GitHub, after choosing the issue.

## What Changes

- Relevant issues say when an open pull request mentions them, and when it last changed.
- The numbers are read from the pull request answer that is already fetched for the activity signals. Only issue numbers and dates are stored.

Not included: ranking such issues lower. That changes recommendations and needs its own change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `issue-ingestion`: which issues an open pull request mentions.
- `issue-matching`: the note on the issue detail endpoint and page.
- `recommendations-view`: the note in the list of relevant issues.

## Impact

- Backend: `services/github/client.py` (pull request sample), `services/repositories/analysis.py`, one field on `Repository` (one migration), issue and recommendation serializers.
- API: `open_pull_request_updated_at` for relevant issues and in the issue detail (additive); generated types.
- GitHub: no additional request.
- Order: `newcomer-merges` changes the same sample; implement this one first.
