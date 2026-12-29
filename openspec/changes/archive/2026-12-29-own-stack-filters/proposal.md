## Why

The language and framework filters of the recommendations offer the same 7 languages and 6 frameworks to everyone. A Ruby or Laravel developer cannot choose their own stack, although the API accepts every language and skill of the catalog. And nothing leads from a skill on the profile to the projects that use it.

## What Changes

- The two filters offer the user's own languages and frameworks first, then the fixed ones, without duplicates.
- An opened language or framework on the profile links to the recommendations filtered by it.
- No ranking change, no API change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendations-view`: the offered filter values, and the link from a skill.

## Impact

- Frontend only: `features/recommendations/{RecommendationList.tsx,messages.ts}`, `features/profile/SkillGroups.tsx`.
- Uses data the page already loads (profile languages and skills).
