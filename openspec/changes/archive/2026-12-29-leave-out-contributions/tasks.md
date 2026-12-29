## 1. Backend

- [x] 1.1 Let `leave_out` take the relation (own or contributed), with one error for ids outside the set
- [x] 1.2 Leave out contributor links with `counts_for_profile=False` in `build_input`
- [x] 1.3 Add the list and the `excluded` endpoint, with serializers and URLs
- [x] 1.4 Tests: every scenario of the first two requirements, a running sync and a running analysis, deletion of the GitHub data, isolation between users

## 2. Frontend

- [x] 2.1 Run `npm run api:sync`
- [x] 2.2 Move draft, Save, Cancel and the error out of `RepositoryList` into one component and use it for both lists
- [x] 2.3 Add the contributed projects section, its query and mutation, and the key in the `github` data area
- [x] 2.4 Name the choice on the privacy page
- [x] 2.5 Tests for the scenarios of the page requirement; the existing repository list tests stay green

## 3. Check and release

- [x] 3.1 Run backend and frontend tests, lint, format and types
- [x] 3.2 Leave out one project locally and compare profile, searches and recommendations; undo it (2026-12-29, on a temporary copy: FastAPI and SQLAlchemy disappear, 31 of 38 scores change, no search changes; undo restores everything)
- [x] 3.3 Update `ideas.md`, `CHANGELOG.md`, `features.txt`, versions, `CLAUDE.md` §7 and `CLAUDE_HISTORY.md`
