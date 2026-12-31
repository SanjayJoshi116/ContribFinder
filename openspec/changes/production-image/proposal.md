## Why

The backend image is built by nobody but a future deployment: CI has no job for it, and the owner's machine has no Docker. It also contains the test and lint tools, and it serves the admin without styles and scripts, because nothing collects or serves those files. The admin is the only way to deactivate a user.

## What Changes

- The image contains the admin's static files, and the web server serves them.
- The image is built without the test and lint tools. Docker Compose for development keeps them.
- A CI job builds the image, migrates, starts web server, worker and scheduler with production settings, and checks that they work together.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `developer-tooling`: CI starts the production image; what the image contains.
- `api-platform`: static files of the admin in production.

## Impact

- New dependency: `whitenoise` (6.12.0 supports the Django version in use; no dependencies of its own).
- `apps/backend/Dockerfile`, `.dockerignore`, `config/settings/production.py`, `.github/workflows/ci.yml`, README.
- CI: one more job, a few minutes, beside the others. Making it a required check is a repository setting that only the owner can change.
- The frontend image stays a development image. No migration, no API change.
