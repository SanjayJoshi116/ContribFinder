## 1. Storage and API

- [x] 1.1 Add `learning_goals` to `DeveloperProfile` with a reversible migration
- [x] 1.2 Add the service that stores the list (job locks, profile lock) and starts a discovery, or a generation without a connected account
- [x] 1.3 Add `PUT /profile/goals`, `GET /skills` and the field of the profile response, with tests for the first two requirements

## 2. Searches

- [x] 2.1 Pass the goals to the query planner and let goals and own skills take turns in the language and skill strategies
- [x] 2.2 Tests for the scenarios, and that a plan without goals is unchanged

## 3. Ranking and reasons

- [x] 3.1 Add `LEARNING_GOAL_CONFIDENCE` with a system check and `.env.example`
- [x] 3.2 Load the goals into `DeveloperFeatures` and use them in the three signals, with `goal` marked in the evidence; issue matching and matched marks keep the shown confidence
- [x] 3.3 Name goals separately in the skill, language and framework texts
- [x] 3.4 Tests for all scenarios; the baseline test proves that nothing changes without goals
- [x] 3.5 Leave goals out of `export_benchmark_developer` and say so in its output

## 4. Frontend

- [x] 4.1 Run `npm run api:sync`
- [x] 4.2 Add the goals form to the profile page (native select grouped by category, up to three, Save) and the privacy sentence
- [x] 4.3 Tests for the page scenarios

## 5. Check and release

- [x] 5.1 Run backend and frontend tests, lint, format and types
- [ ] 5.2 Set one goal locally with a real discovery: how many projects for it are found and ranked, and at which places. The owner decides whether 0.40 stays
- [x] 5.3 Update `ideas.md`, `CHANGELOG.md`, `features.txt`, versions, `CLAUDE.md` §7 and `CLAUDE_HISTORY.md`
