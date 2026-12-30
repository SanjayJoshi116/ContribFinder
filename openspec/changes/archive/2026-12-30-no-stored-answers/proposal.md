## Why

API answers carry no `Cache-Control`, unlike the admin's pages. They hold the profile, saved projects and account data. A browser may keep a copy on disk, which stays on a shared computer after signing out, and a proxy in between is not told to leave them alone.

## What Changes

- Every JSON answer says `Cache-Control: private, no-store`, unless a view sets the header itself.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `api-platform`: a new requirement on storing answers.

## Impact

- Backend: the middleware in `core/csp.py`, which already handles JSON answers.
- Speed: none. The app keeps its data in memory, the API sends no `ETag` or `Last-Modified`, and the cache for GitHub answers is on the server.
- API schema, frontend, stored data: none.
