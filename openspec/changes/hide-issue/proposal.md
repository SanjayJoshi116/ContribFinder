## Why

Only whole projects can be hidden. An issue the user has read and does not want keeps its place on the project page and in the issue list until it closes, and places are scarce: 15 of the 27 projects with relevant issues in the local list use all five. There is also no feedback on issues beyond opening them.

## What Changes

- An issue can be hidden from its page. It leaves the project's relevant issues and the issue list at once, and the next best one takes its place.
- The project page lists the issues the user hid there, each with "Show again".
- Hiding an issue changes neither the score, the order nor the label of any project.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendation-feedback`: hiding and showing issues, and the events for it.
- `issue-matching`: hidden issues are not shown but still count for the project's signals.

## Impact

- Backend: a new model for hidden issues and two feedback actions (reversible migrations), `services/feedback.py`, `services/matching`, data deletion.
- API: `POST` and `DELETE /api/v1/issues/{id}/dismiss`, `hidden_issues` in the recommendation detail; additive (OpenAPI stays `2.0.0`); generated types.
- Frontend: the issue page, the relevant issues on the project page, `PrivacyPage.tsx`.
- GitHub requests: none. Each action starts one generation.
- **Not before the owner has judged the issue rules (K-9):** the judging sheet compares stored with newly chosen issues, and hidden ones would distort it. Not before `issue-list` is archived either.
