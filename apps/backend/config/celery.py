import os
from typing import Any

from celery import Celery
from celery.signals import beat_init, task_success, worker_init

# Same default as wsgi.py, so web and workers never differ by accident; the local runners and
# compose set development explicitly.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")

app = Celery("contribfinder")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@worker_init.connect
@beat_init.connect
def _check_configuration(**kwargs: Any) -> None:
    from django.core.management.base import CommandError

    from core.startup import run_startup_checks

    try:
        run_startup_checks()
    except CommandError as exc:
        # Celery only logs an Exception raised by a signal handler, and would start anyway.
        raise SystemExit(str(exc)) from exc


@task_success.connect
def _record_periodic_run(sender: Any, **kwargs: Any) -> None:
    from core.health import record_background_run

    record_background_run(sender.name)
