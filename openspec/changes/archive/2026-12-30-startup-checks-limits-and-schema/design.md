## Context

`run_startup_checks()` runs Django's system checks when `RUN_STARTUP_CHECKS` is set (production only): from `wsgi.py`, and from Celery's worker and beat signals. `core/checks.py` covers all 61 numeric and 10 structured settings, but not the three limits inside `REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]`. Tried: DRF reads a limit only when a request arrives, and raises then; `0/min` and `-5/min` are accepted.

## Goals / Non-Goals

**Goals:** a wrong limit or an old database stops the start with a clear message.

**Non-Goals:** migrating automatically at the start (several processes start at once), reporting migrations in the health answer (a server that refuses to start never gets to say so), moving checks to other modules.

## Decisions

**D1. The limits are checked by a pattern: a whole number above 0, a slash, and a word that starts with s, m, h or d,** which is what DRF reads. One new check id. DRF's own parser alone is not enough, since it accepts 0 and negative numbers.

**D2. The migration check is a plain function in `core/startup.py`, called after the system checks have passed, not a registered system check.** `migrate` runs the registered checks itself, and an error there would block the very command that fixes it.
It asks `MigrationExecutor` for the plan to the latest migrations of the code. Migrations only the database knows are not in that plan, so a rollback starts. It took 0.6 s locally, once per process.

**D3. A database error is logged with its type only, and the start goes on.** Otherwise an outage of the database would also prevent restarts, and a server that is up recovers by itself.

**D4. The connection is closed after the check.** Celery's prefork worker and a preloading web server fork afterwards, and a PostgreSQL connection must not be shared by two processes.

**D5. The coverage test reads `config/settings/base.py`** for names set through `env.int`, `env.float`, `env_mapping` and `env_json`, and expects each in `core/checks.py`. Reading the text is crude, but needs no registration and passes today. The rule in CLAUDE.md is replaced by a pointer to the test.

## Risks / Trade-offs

- [New code started before the migration now fails instead of half working] → Intended; the README says to migrate first.
- [Migrations that break the version still running] → Not covered here; the same as today.
- [`test_valid_configuration_passes` runs without a database today] → It needs database access.

## Migration Plan

No data change. Deploy: migrate, then start.
