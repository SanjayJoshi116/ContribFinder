"""Startup validation for production processes (change security-hardening)."""

from collections.abc import Iterator
from unittest.mock import MagicMock, patch

import pytest
from celery.signals import worker_init
from django.core.checks import Error, Warning
from django.core.management import call_command
from django.core.management.base import CommandError, SystemCheckError
from django.db import OperationalError, connection
from django.db.migrations.recorder import MigrationRecorder

from config.celery import _check_configuration
from core.startup import run_startup_checks

from .checks_helpers import use_production_values


@pytest.fixture
def close(db: None) -> Iterator[MagicMock]:
    """Closing the real connection would end the test's transaction."""
    with patch.object(connection, "close") as close:
        yield close


def test_inactive_unless_enabled(settings) -> None:
    settings.RUN_STARTUP_CHECKS = False
    settings.TOKEN_ENCRYPTION_KEYS = []
    run_startup_checks()  # does nothing


def test_valid_configuration_passes(settings, close: MagicMock) -> None:
    use_production_values(settings)
    run_startup_checks()
    close.assert_called_once_with()


def test_invalid_configuration_refuses_to_start(settings) -> None:
    use_production_values(settings)
    canned = [Error("keys missing", id="core.E001"), Warning("minor", id="core.W002")]
    with (
        patch("core.startup.checks.run_checks", return_value=canned),
        pytest.raises(SystemCheckError, match=r"core\.E001") as raised,
    ):
        run_startup_checks()
    assert "core.W002" not in str(raised.value)


def test_warnings_are_logged_not_fatal(
    settings, close: MagicMock, caplog: pytest.LogCaptureFixture
) -> None:
    use_production_values(settings)
    canned = [Warning("proxy", id="core.W002")]
    with patch("core.startup.checks.run_checks", return_value=canned):
        run_startup_checks()
    assert "core.W002" in caplog.text


def test_worker_and_beat_init_run_the_checks() -> None:
    with patch("core.startup.run_startup_checks") as checks:
        _check_configuration(sender=None)
    checks.assert_called_once_with()


@pytest.mark.parametrize("error", [SystemCheckError("bad setting"), CommandError("behind")])
def test_an_error_stops_the_worker_and_beat(error: CommandError) -> None:
    """Celery logs an Exception of a signal handler and goes on; only SystemExit gets through."""
    with (
        patch("core.startup.run_startup_checks", side_effect=error),
        pytest.raises(SystemExit, match=str(error)),
    ):
        worker_init.send(sender=None)


# --- Migrations (change startup-checks-limits-and-schema) ---------------------------------


def _forget_last_migration() -> None:
    """The newest accounts migration: no other app's migration depends on it."""
    recorder = MigrationRecorder(connection)
    name = max(name for app, name in recorder.applied_migrations() if app == "accounts")
    recorder.record_unapplied("accounts", name)


def test_a_missing_migration_refuses_to_start(settings, close: MagicMock) -> None:
    use_production_values(settings)
    _forget_last_migration()
    with pytest.raises(CommandError, match=r"lacks 1 migration\(s\).*manage\.py migrate"):
        run_startup_checks()
    close.assert_called_once_with()


def test_a_migration_of_a_newer_version_does_not_block(settings, close: MagicMock) -> None:
    use_production_values(settings)
    MigrationRecorder(connection).record_applied("accounts", "9999_from_a_newer_version")
    run_startup_checks()


def test_a_database_outage_only_warns(
    settings, close: MagicMock, caplog: pytest.LogCaptureFixture
) -> None:
    use_production_values(settings)
    error = OperationalError("connection to host db.internal failed")
    with patch("core.startup.MigrationExecutor", side_effect=error):
        run_startup_checks()
    assert "Migrations not checked: database error (OperationalError)" in caplog.text
    assert "db.internal" not in caplog.text
    close.assert_called_once_with()


def test_missing_migrations_are_ignored_outside_production(settings, close: MagicMock) -> None:
    settings.RUN_STARTUP_CHECKS = False
    _forget_last_migration()
    run_startup_checks()


def test_the_migrate_command_is_not_blocked(settings, close: MagicMock) -> None:
    use_production_values(settings)
    _forget_last_migration()
    call_command("migrate", plan=True, skip_checks=False, verbosity=0)
