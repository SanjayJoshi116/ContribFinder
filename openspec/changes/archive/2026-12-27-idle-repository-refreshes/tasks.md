## 1. Shared rule

- [x] 1.1 `services/sessions.py`: the users who can have a session (D1); `due_profiles` uses it, with its existing tests unchanged

## 2. Backlog

- [x] 2.1 `queue_batch`: STALE, DISCOVERED and FAILED only from pools of those users (D3); module docstring
- [x] 2.2 Tests: the four new scenarios, a deactivated user, the exact age boundary, a user without `last_login`, a released name in an idle pool still queued; existing backlog tests pass

## 3. Checks and release

- [x] 3.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
