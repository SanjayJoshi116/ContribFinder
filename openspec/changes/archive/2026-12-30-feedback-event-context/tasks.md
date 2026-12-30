## 1. Backend

- [x] 1.1 Add the three fields with a reversible migration and fill them in `_event` (D1, D2); tests: every action, regenerated and removed recommendation, closed issue, no recommendation, no API response contains them, deleted with the GitHub data

## 2. Frontend

- [x] 2.1 Record the guide link on the project and the issue page and the saved page's GitHub link (D3); tests: click and middle button, a saved project that is not recommended sends nothing
- [x] 2.2 Name the stored values in the privacy page's entry on feedback events; test

## 3. Checks and release

- [x] 3.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format check, typecheck, build
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move both ideas to "Shipped" in `ideas.md`
