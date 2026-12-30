"""Refuse to serve or run jobs with invalid configuration (production web server and workers).

Django runs system checks only for management commands; gunicorn and Celery never do. The WSGI
module and Celery's worker/beat init signals call `run_startup_checks()`, which is active when
`RUN_STARTUP_CHECKS` is set (production settings). It also refuses a database that lacks a
migration of this code; that is no system check, because `migrate` runs those itself.
"""

import logging

from django.conf import settings
from django.core import checks
from django.core.management.base import CommandError, SystemCheckError
from django.db import DatabaseError, connection
from django.db.migrations.executor import MigrationExecutor

logger = logging.getLogger(__name__)


def run_startup_checks() -> None:
    if not settings.RUN_STARTUP_CHECKS:
        return
    errors = []
    # As `manage.py check`: a silenced message is dropped whatever its level; Django's
    # deployment checks (warnings) are logged, never blocking.
    for message in checks.run_checks(include_deployment_checks=True):
        if message.is_silenced():
            continue
        if message.is_serious():
            errors.append(str(message))
        else:
            logger.warning("System check %s", message)
    if errors:
        raise SystemCheckError("Configuration errors, refusing to start:\n" + "\n".join(errors))
    _refuse_missing_migrations()


def _refuse_missing_migrations() -> None:
    """Migrations only the database knows (an older version started again) are not in the plan."""
    try:
        executor = MigrationExecutor(connection)
        missing = len(executor.migration_plan(executor.loader.graph.leaf_nodes()))
    except DatabaseError as exc:
        # The type only: the message can hold the address. The server recovers with the database.
        logger.warning("Migrations not checked: database error (%s)", type(exc).__name__)
        return
    finally:
        # Worker processes fork after this and must not share a connection.
        connection.close()
    if missing:
        raise CommandError(
            f"The database lacks {missing} migration(s), refusing to start. "
            "Apply them with: python manage.py migrate"
        )
