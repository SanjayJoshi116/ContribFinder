## 1. Evidence

- [x] 1.1 Add `contributed_topic` to `SkillSource` with a reversible migration, and its weight 0.30 to `EVIDENCE_WEIGHTS` and `.env.example`; confirm that a partial `EVIDENCE_WEIGHTS` override keeps the default and that the startup check covers the new source
- [x] 1.2 In `collectors.py`, take pull request, push and repeated evidence from languages only, and give one `contributed_topic` record per topic skill and project, without skills of the category `language`
- [x] 1.3 Unit tests for every scenario of the spec, and update the existing collector tests that expect topics to count as pull requests
- [x] 1.4 Test that `contributed_topic` evidence never raises `repo_count` ("your repositories") in the matching features

## 2. Interface

- [x] 2.1 Run `npm run api:sync` and commit the schema and types
- [x] 2.2 Add the label "Topic of a project you contributed to" and a distinct bar label part in `features/profile/evidence.ts`, with a test

## 3. Check and release

- [x] 3.1 Compare each stored profile before and after with `analyze()`, storing nothing: skills whose confidence changes, skills that disappear, experience level. The owner decides whether 0.30 stays (compared 2026-12-29 on the one real profile: SQL disappears, FastAPI and SQLAlchemy 0.99 to 0.30, pytest to 0.80, Tailwind CSS to 0.72, level unchanged; owner decided the same day: 0.30 stays)
  - 2026-12-29, one profile: SQL disappears; FastAPI and SQLAlchemy 0.99 to 0.30, pytest to 0.80, Tailwind CSS to 0.72; skills at 0.5 or above 29 to 26; experience level unchanged (intermediate). Open: the owner's decision
- [x] 3.2 Run backend and frontend tests, lint, format and types; regenerate `/sample` only if `tests/test_sample.py` fails
  - 2026-12-29: lint, format and types pass. Tests written, not run yet (owner's request)
- [x] 3.3 Run `reanalyze_profiles` locally and look at the profile page and the recommendations (2026-12-29, on a temporary copy of the local database, with all nine changes)
- [x] 3.4 Update `ideas.md`, `CHANGELOG.md`, `features.txt`, versions and `CLAUDE_HISTORY.md` (with the reason no benchmark run decided it)
