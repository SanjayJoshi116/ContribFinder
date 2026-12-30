## Why

The kind of work is unknown for 47 of 100 recommended issues. Titles are read for documentation, tests, CI and bugs, but not for features, although 56 of 291 unknown titles start with "[Feature]", "feat:" or "Enhancement:", and 23 more with "Add" or "Support". Also, 21 of 94 recommended issues were opened by the project itself. That says the project wants the work, and the user cannot see it.

## What Changes

- Titles that ask for a feature give the contribution type "Feature" when nothing else decides.
- An issue opened by a member or owner of the project says "Opened by the project".

Neither changes which issues are recommended.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `issue-analysis`: feature words in titles.
- `issue-ingestion`: whether the project opened the issue.
- `issue-matching`: the note on the issue detail endpoint and page.
- `recommendations-view`: the note in the list of relevant issues.

## Impact

- Backend: `services/issues/classify.py`, `services/github/client.py`, one field on `Issue` (one migration), issue and recommendation serializers, `check_github_api`.
- API: `opened_by_project` for relevant issues and in the issue detail (additive); generated types.
- GitHub: no additional request.
- The filter by contribution type finds more projects for "Feature".
