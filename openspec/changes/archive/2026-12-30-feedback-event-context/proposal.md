## Why

An event stores label, rank and configuration version, but not the signal values, and the next generation overwrites those; an opened issue loses its type and difficulty when it closes. Nobody can later tell which signal led to the hidden projects, and what is not stored now cannot be recovered. Two ways to GitHub also record nothing: "Open on GitHub" on the saved page and "Read the contributing guide", perhaps the clearest sign of interest.

## What Changes

- Every feedback event about a recommendation keeps the signal values the recommendation had, and an opened issue keeps its contribution type and difficulty. Internal, never returned by the API.
- Following the contributing guide, or a saved project's GitHub link, is recorded as `opened_repository` while the project is recommended.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendation-feedback`: what an event stores, and which links record one.

## Impact

- Backend: three fields on `RecommendationFeedback` (one reversible migration), `services/feedback.py`.
- Frontend: `SavedPage.tsx`, `ContributingGuideLink` on the project and the issue page, `PrivacyPage.tsx`.
- API, scoring, feedback report: unchanged; the report counts a project once however often it is opened.
- Privacy: the values are derived from the profile, are deleted with the event, and the privacy page names them.
