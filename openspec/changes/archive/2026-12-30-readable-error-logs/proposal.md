## Why

"An unexpected error occurred" cannot be matched to a line in the log, so a user's report does not lead to the fault. And the filter that masks secrets in the log is wrong at both ends: it hides harmless values that help to find a fault (`error_code=rate_limited`, `status_code=404`), and lets a password inside an address (`postgres://user:password@host`) pass. No leak is known; the filter is the second line of defence.

## What Changes

- An unexpected error (HTTP 500) gets a short random number, in the log entry with its traceback and in the answer. A page that could not load because of it shows the number.
- The log filter masks passwords inside addresses, and `code` and `state` only as whole names or as the known OAuth names.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `api-platform`: what the answer to an unexpected error holds.
- `web-client`: a new requirement to show the number.
- `github-authentication`: what log output masks.

## Impact

- Backend: `config/exceptions.py`, `core/views.py`, `core/logging.py`.
- Frontend: `components/Loaded.tsx`, `components/DeadEnd.tsx`.
- API: the existing optional `details` of the error answer is filled for `server_error`. The schema does not change.
- The number is random and says nothing about the user or the fault.
