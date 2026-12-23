## 1. Upgrades

- [x] 1.1 Backend: `uv lock --upgrade-package django` (5.2.20)
- [x] 1.2 Root: `npm update cross-spawn` (7.1.2)
- [x] 1.3 Frontend (owner): `npm update react-router vite cross-spawn --allow-remote=all`
  (8.5.5, 8.4.5, 7.1.2)
- [x] 1.4 Remove the unused `picomatch` entry from `audit-accepted.json`
- [x] 1.5 Backend: `uv lock --upgrade-package sqlparse` (0.6.1)
- [x] 1.6 Frontend (owner): `npm update es-toolkit parse5 --allow-remote=all` (1.54.0, 8.1.1)

## 2. Checks

- [x] 2.1 Backend: `uv run pytest`, `ruff check`, `ruff format --check`, `mypy`
- [x] 2.2 Frontend: tests, lint, format, typecheck, build
- [x] 2.3 Root: `npm run test:scripts`, `lint:scripts`, `format:scripts`
- [x] 2.4 `npm run audit:deps` and `npm run check:version`

## 3. Release

- [x] 3.1 Version, CHANGELOG, features.txt, README, CLAUDE.md, CLAUDE_HISTORY.md, Bug_Backlog.md
- [x] 3.2 Add the frontend versions to the release notes
- [x] 3.3 Archive (`skip_specs`)
