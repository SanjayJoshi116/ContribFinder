## Why

Two settings can make the app do something else than it tells its users. `GITHUB_OAUTH_SCOPES=repo` asks them for access to their private code, while the landing and privacy pages say that only public data is read and no extra permission is granted. And the privacy page states 14 and 90 days in fixed text, while the four settings behind them can be changed without anyone noticing.

## What Changes

- Only the GitHub scopes `read:user` and `user:email` can be configured. Any other scope is a configuration error.
- A test ties the default periods to the text of the privacy page.
- A changed period gives a warning at the start that says to change the page too.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `github-authentication`: which scopes can be configured.
- `data-controls`: the periods on the privacy page follow the settings.

## Impact

- Backend: `core/checks.py` (one error, one warning), `test_privacy_coverage.py`, `.env.example`, README.
- The default (no scopes, 14 and 90 days) stays. No migration, no API change, no change on the page.
