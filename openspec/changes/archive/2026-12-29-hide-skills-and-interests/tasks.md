## 1. Backend

- [x] 1.1 Add `hidden_skills` and `hidden_interests` to `DeveloperProfile` with a reversible migration
- [x] 1.2 Leave hidden slugs out in the analysis, before the experience level and the summary
- [x] 1.3 Add the service that stores the set (job locks, profile lock, `analyze_new_choice`) next to `leave_out`
- [x] 1.4 Add `PUT /profile/hidden` and the two fields of the profile response
- [x] 1.5 Tests: every scenario of the first two requirements, a running sync, a slug that left the catalog, and that preferences and hidden lists survive an analysis

## 2. Frontend

- [x] 2.1 Run `npm run api:sync`
- [x] 2.2 Add the hide button to the opened skill and interest, the hidden list with "Show again", and the mutation that reverts only its own entry when it fails
- [x] 2.3 Name the choice on the privacy page
- [x] 2.4 Tests for the page scenarios, focus included

## 3. Check and release

- [x] 3.1 Run backend and frontend tests, lint, format and types
- [x] 3.2 Hide one skill and one interest locally, look at searches and recommendations, and show them again (2026-12-29, on a temporary copy: React and "AI / machine learning" leave searches and reasons, 16 of 38 scores change; showing them again restores everything)
- [x] 3.3 Update `ideas.md`, `CHANGELOG.md`, `features.txt`, versions, `CLAUDE.md` §7 and `CLAUDE_HISTORY.md`
