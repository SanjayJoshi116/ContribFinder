## Context

`config/settings/base.py` reads about 60 numbers with `env.int` / `env.float` and a few switches with `env.bool` from django-environ. Two tests (`test_env_example.py`, `test_config_checks.py`) find settings by looking for these calls in the source. JSON and list settings have helpers with clear errors already.

## Goals / Non-Goals

**Goals:** the error names the setting, with the smallest change to the settings file.

**Non-Goals:** one table that describes every setting; comparing how Node and Python read `.env` at runtime (no known file is affected); checking the names in the process environment.

## Decisions

**D1. A subclass of `environ.Env` that overrides `int`, `float` and `bool`.** It treats a blank value as unset and turns a `ValueError` into `ImproperlyConfigured` with the name. The calls in the settings files stay as they are, and so do the two tests that read them. `env = SettingsEnv()` replaces the instance.
Alternative: helpers like `env_int(...)` next to `env_json`. About 70 changed lines and both tests to adapt, for the same result.

**D2. Switches are checked against both word lists.** The library knows the words for yes only, and everything else is no. The list for no is ours.

**D3. A blank text means the default only where blank makes no sense:** `DATABASE_URL`, `FRONTEND_URL`, `GITHUB_OAUTH_REDIRECT_URI`, `LOG_LEVEL`. Not in general: an empty `ISSUES_ENTRY_LABELS` means none, an empty `REDIS_URL` means no Redis, and the spec wants an error for an empty `THROTTLE_ANON`.

**D4. The error does not show the value.** Someone may paste a secret into the wrong line, and errors end in logs. `env_json` does the same.

**D5. The name comparison is a system check with a warning (`core.W005`).** `base.py` records the path of the `.env` file only when it reads the whole file, so tests, browser tests and containers skip the check. Known names come from `.env.example`, which a test keeps complete. `difflib.get_close_matches` with cutoff 0.8 was tried on 13 names: it finds `DISCOVERY_MAX_QUERYS`, `GITHUB_CLIENTID`, `LOGLEVEL` and `REDIS_URI`, and leaves `GITHUB_TOKEN`, `UV_BIN`, `COMPOSE_PROJECT_NAME`, `SENTRY_DSN`, `VITE_API_PROXY_TARGET` and `POSTGRES_PASSWORD` alone.
Alternative: report every unknown name. It would complain about names that belong there.

## Risks / Trade-offs

- [A start with a strange switch value now fails] → Intended; the message lists the accepted words.
- [A very wrong name, such as `CORS_ORIGINS`, is not similar enough and stays silent] → Accepted, a lower cutoff would give false alarms.
- [Workers in development do not run the checks] → `npm start` runs `runserver`, which does.
