## Why

A user can leave their own repositories out of their profile, but not a project they contributed to. One pull request to a project they will never touch again keeps shaping their skills, interests, searches and recommendations, and the app does not even list these projects.

## What Changes

- The profile page lists the projects the user contributed to, with the number of merged pull requests and pushes.
- The user chooses which of them count for the profile, as for their own repositories. All count until they decide otherwise.
- A left-out project gives no evidence for skills or interests and does not count for the experience level. The project itself, the "you contributed here" marks and its place among the candidates do not change.
- **Changes what users are recommended**, but only for users who use it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `developer-profile`: listing contributed projects, leaving them out, saving that choice, and the section on the page.

## Impact

- Backend: `services/profiling/choice.py`, `services/profiling/analysis.py`, `github/api.py`, `github/serializers.py`, `github/urls.py`.
- API: `GET /api/v1/profile/contributions` and `PUT /api/v1/profile/contributions/excluded` (new; nothing existing changes); generated types.
- Frontend: `features/sync` (list, choosing), `AppShell`, the `github` data area, one sentence on the privacy page.
- No migration: `UserRepository.counts_for_profile` exists on every link. No GitHub request.
