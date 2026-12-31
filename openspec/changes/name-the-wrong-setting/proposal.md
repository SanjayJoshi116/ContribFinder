## Why

The app promises that a wrong setting is reported as a configuration error. For plain numbers it is a traceback without the setting's name (`GITHUB_MAX_PAGES=ten`, also an empty `GITHUB_MAX_PAGES=`), and a small-letter `LOG_LEVEL=info` stops the start with "Unable to configure logger 'django'". Other mistakes are not reported at all: `SECURE_SSL_REDIRECT=enabled` turns the redirect to HTTPS off, `DATABASE_URL=` starts without a database, and a misspelled name such as `DISCOVERY_MAX_QUERYS` is ignored.

## What Changes

- A number, switch or log level that cannot be read stops the start with an error that names the setting and says what is expected.
- An empty number, switch, log level, `DATABASE_URL`, `FRONTEND_URL` or `GITHUB_OAUTH_REDIRECT_URI` means the default, as it already does for JSON settings.
- `LOG_LEVEL` is accepted in small letters.
- A name in `.env` that looks like a misspelled setting gives a warning with the closest known name.
- `.env.example` says how to write comments and values that contain `#`, because Node and Python read them differently.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `api-platform`: how wrong, empty and misspelled settings are reported.

## Impact

- Backend: `config/settings/base.py` (the reader), `core/checks.py` (one warning), tests.
- `.env.example`: two lines of explanation.
- A start that worked by accident with an unknown switch value now stops. Nothing changes for valid values; no migration, no API change.
