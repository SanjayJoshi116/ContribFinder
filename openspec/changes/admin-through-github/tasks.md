## 1. Preconditions

- [ ] 1.1 Confirm the owner's decision that the admin depends on GitHub sign-in; otherwise stop

## 2. Backend

- [ ] 2.1 Serve the admin's login address (D1, D2); tests: signed out, correct password posted, signed in without staff (no loop), staff, a deep admin link, the sign-in limit applies
- [ ] 2.2 Add `set_staff`, the command and the two audit actions with a reversible migration (D3, D4); tests: granted, removed with an open session, repeated, unknown, inactive, audit entry without address

## 3. Documentation

- [ ] 3.1 README: how to become staff, two-factor sign-in, what to do when GitHub is down; name the command in CLAUDE.md §6

## 4. Checks and release

- [ ] 4.1 Run in parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`
- [ ] 4.2 Try it once locally with the owner's account: signed out, before and after the command
- [ ] 4.3 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
