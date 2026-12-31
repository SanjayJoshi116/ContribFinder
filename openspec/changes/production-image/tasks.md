## 1. Image

- [x] 1.1 Add `whitenoise` to the dependencies and to the production middleware (D1, D2); tests with a temporary folder of collected files: style served with security headers, unknown file 404, path outside refused
- [x] 1.2 Dockerfile: `--no-dev` by default, `collectstatic` step (D3, D4); `staticfiles` in `.dockerignore` (`.gitignore` has it)

## 2. CI

- [x] 2.1 Add the job `production-image` (D5, D6) with a time limit, actions pinned to commits, no stored token, and the logs on failure
- [ ] 2.2 On the pull request: the job passes; then break the worker in one commit, see it fail with the log, and take that commit back
- [x] 2.3 Check in the job that the test runner is not installed in the image

## 3. Documentation

- [x] 3.1 README "Deploying behind a proxy": build and start commands for the three processes, route `/api/`, `/admin/` and `/static/` to Django; CLAUDE.md §6: the job is the only check of the image

## 4. Checks and release

- [x] 4.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`, and `npm run audit:deps` for the new dependency
- [ ] 4.2 Ask the owner whether the job becomes a required check (repository setting)
- [x] 4.3 Release housekeeping (CLAUDE.md §8); move the ideas to "Shipped" in `ideas.md`
