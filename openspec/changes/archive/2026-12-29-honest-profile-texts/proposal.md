## Why

Three texts say more or less than the app knows. The privacy page does not mention the experience level the app estimates, stores and uses, although its list must match what is stored. The summary says "Frequently uses" about a framework known from one topic on one repository. And a skill last seen years ago looks like a current one.

## What Changes

- The privacy page names the estimated experience level, what it is used for, and that it is not shown.
- The summary names only skills with a confidence of at least 0.5, the existing limit for "well evidenced".
- A skill whose newest evidence is more than a year old says when it was last seen.
- Two leftovers nothing reads are deleted: the first observation date of a skill, and the interests that catalog skills imply.
- No ranking change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-controls`: the experience level on the privacy page.
- `developer-profile`: the limit for the summary; the age of a skill on the profile page.

## Impact

- Backend: `services/profiling/{analysis,taxonomy}.py`, `developers/models.py` (one migration that removes a column).
- Frontend: `PrivacyPage.tsx`, `features/profile/{evidence.ts,SkillGroups.tsx}`.
- No API change. Summaries change at the next analysis.
