## Why

A user who chooses a project cannot see whether people outside its team get pull requests merged. In 27 of 40 measured projects somebody with only one or two merged pull requests had one merged in the last 90 days; in 13 nobody did, although some of those merge every day.

## What Changes

- The detail page shows a fact: "Occasional contributors with a merged pull request in 90 days: at least 7 people".
- It is counted from the pull request answer that is already fetched. No names are stored.

Not included: any use in the ranking, and any judgment such as "friendly".

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-activity`: the count and how it is made.
- `recommendations-view`: the fact on the detail page.

## Impact

- Backend: `services/github/client.py`, `services/repositories/analysis.py`, one field on `RepositorySnapshot` (one migration), `recommendations/serializers.py`.
- API: one additional activity signal in the recommendation detail (additive); generated types.
- GitHub: no additional request.
- Order: after `issues-with-open-pull-requests`, which changes the same sample.
