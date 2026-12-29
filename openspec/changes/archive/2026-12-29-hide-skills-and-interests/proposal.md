## Why

Detection makes mistakes, and people move on. A user who sees a wrong skill or interest on their profile can only leave out whole repositories. The wrong entry keeps steering searches and ranking.

## What Changes

- The user can hide a single skill or interest on the profile page, and show it again.
- A hidden entry is left out of the profile: no search, match, reason or summary uses it.
- Hidden entries are listed by name on the profile page, so nothing disappears without a way back.
- **Changes what users are recommended**, but only for users who use it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `developer-profile`: hiding skills and interests, the API for it and the controls on the page.

## Impact

- Backend: two fields on `DeveloperProfile` (one migration), `services/profiling/analysis.py`, `services/profiling/choice.py`, `developers/api.py`, `developers/serializers.py`.
- API: `PUT /api/v1/profile/hidden` (new); `hidden_skills` and `hidden_interests` in `GET /api/v1/profile` (additive); generated types.
- Frontend: `features/profile` (controls, hidden list), one sentence on the privacy page.
- No GitHub request by itself; the new analysis starts a discovery as every changed choice does.
