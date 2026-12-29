## Why

ContribFinder only knows what a user has already done in public. Nobody can say "I want to learn Rust", and someone with little public code gets few matches and no way to improve them. A README line such as "currently learning Rust" even counts as knowing Rust.

## What Changes

- The user can name up to three learning goals from the skill catalog on the profile page.
- Discovery also searches for projects that use a goal, within the same search budget.
- In the ranking a goal counts like a weakly shown skill (default 0.40), so projects that use it can pass the minimum score. A skill the user has shown more strongly keeps its own value.
- Reasons say it plainly: "Uses Rust, which you want to learn". A goal is never presented as something the user knows, and never appears among their skills.
- **Changes what users are recommended**, but only for users who set a goal.

## Capabilities

### New Capabilities

- `learning-goals`: naming goals, storing and deleting them, and how searches, ranking and reasons use them.

### Modified Capabilities

- `recommendation-engine`, `data-controls`: a discovery that fails for good is followed by a generation from the stored projects, so a changed goal is never lost. This applies to every failed discovery (owner decision 2026-12-29).
- `sync-jobs`, `web-client`: two scenarios no longer use a failed discovery as the example of an analysis without a generation.

The new capability extends the searches, signals and reasons; for users without goals every other requirement holds as it is.

## Impact

- Backend: one field on `DeveloperProfile` (one migration), `services/discovery/queries.py`, `services/matching/{features,signals}.py`, `services/ranking/explain.py`, `developers/api.py`, a setting for the goal's strength with a system check and `.env.example`.
- API: `PUT /api/v1/profile/goals` and `GET /api/v1/skills` (new), `learning_goals` in `GET /api/v1/profile` (additive); generated types.
- Frontend: a form on the profile page, one sentence on the privacy page.
- GitHub: the search budget per discovery stays the same; saving a changed goal starts one discovery.
