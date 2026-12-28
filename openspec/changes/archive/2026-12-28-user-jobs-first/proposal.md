## Why

All background work shares one queue. A run of the repository upkeep puts up to 50 refreshes into it, and a
sync that a user starts just after waits behind them, by estimate up to one or two minutes. It happens
when the app starts after a day off, which is exactly when somebody is looking at the page.

## What Changes

- Repository refreshes run only when no other task waits. A user's job takes the next free slot.
- Nothing changes in how workers are started or configured.

Not included: a second queue, a slot reserved for users, and stopping a refresh that already runs.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-analysis`: a new requirement that background refreshes give way to other background work.

## Impact

- Backend: the three refresh tasks in `repositories/tasks.py`.
- No API, database, frontend or dependency change.
- Independent of the other changes.
