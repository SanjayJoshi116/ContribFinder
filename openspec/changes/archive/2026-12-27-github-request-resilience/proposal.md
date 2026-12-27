## Why

One timeout or 502 among the hundreds of requests of a sync puts the whole job to sleep for at least
30 seconds and uses one of its 5 attempts. Without a worker it fails the sync outright. Two related
gaps sit next to it: a 403 or 404 on the user's public events fails the sync at once with no retry,
and the client reads a response of any size into memory, including READMEs that strangers control.

## What Changes

- The client repeats a request once, after about a second, when it timed out, lost its connection or
  got a 5xx. Only then does the job's own retry take over. Rate limits are never repeated this way.
- When the public events cannot be read, contributions are built from the pull requests alone, and
  the pushes known before are kept.
- When the pull request search is refused for any lasting reason, not only a 422, the step is skipped
  and the previous contributions are kept.
- The client stops reading a response at a size limit. A README is cut there and stored as
  truncated; any other response counts as unreadable.
- The profile README gets the same limit as candidate READMEs (`REPO_README_MAX_BYTES`, 200 KB).
  Today it has none.

Not included: retries for the sign-in and revocation requests, which have their own rules.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `github-data-sync`: a quick repeat before the job retry, a response size limit, a limit for the
  profile README, and contribution sources that fail separately.

## Impact

- Backend: `services/github/client.py`, `services/github/sync.py`, `services/github/errors.py`,
  `services/repositories/analysis.py` (README cut), two settings with a check and `.env.example`.
- No API, frontend, migration or ranking change.
- First in order: `partial-profile-syncs` and `lasting-contributions` build on it.
