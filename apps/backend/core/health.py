import functools
import logging
from datetime import datetime, timedelta
from typing import Any

import redis
from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.utils import timezone

logger = logging.getLogger(__name__)

OK = "ok"
UNAVAILABLE = "unavailable"
# Local development without Redis (in-process cache, eager Celery). Production requires Redis.
NOT_CONFIGURED = "not_configured"
HEALTHY = frozenset({OK, NOT_CONFIGURED})
LATE = "late"
UNKNOWN = "unknown"

# The most frequent periodic task: its runs say that beat sends and a worker takes tasks.
JOB_RECOVERY = "jobs.recover_stale_jobs"


def check_database() -> str:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        logger.warning("Health check: database unavailable")
        return UNAVAILABLE
    return OK


@functools.cache
def _redis_client(url: str) -> redis.Redis:
    """One client (and connection pool) per process: probes reuse it, and it reconnects by
    itself after an outage."""
    return redis.Redis.from_url(url, socket_connect_timeout=2, socket_timeout=2)


def check_redis() -> str:
    if not settings.REDIS_URL:
        return NOT_CONFIGURED
    try:
        _redis_client(settings.REDIS_URL).ping()
    except Exception:
        logger.warning("Health check: redis unavailable")
        return UNAVAILABLE
    return OK


def _intervals() -> dict[str, float]:
    """Seconds between two runs of each periodic task."""
    schedule: dict[str, dict[str, Any]] = settings.CELERY_BEAT_SCHEDULE
    return {entry["task"]: entry["schedule"] for entry in schedule.values()}


def _key(task: str) -> str:
    return f"health:last_run:{task}"


def _last_runs() -> dict[str, datetime]:
    """By cache key, in one request to the cache."""
    return cache.get_many([_key(task) for task in _intervals()])


def _late_tasks(runs: dict[str, datetime]) -> list[str]:
    # Missed runs are normal: a run that waited for a whole interval expires.
    now = timezone.now()
    return [
        task
        for task, seconds in _intervals().items()
        if (last := runs.get(_key(task))) and now - last > timedelta(seconds=3 * seconds)
    ]


def record_background_run(task: str) -> None:
    """Store when a periodic task last succeeded; other tasks are ignored. No expiry, so a task
    that is down for long stays late. Never raises: the run itself matters more."""
    intervals = _intervals()
    if task not in intervals:
        return
    try:
        now = timezone.now()
        cache.set(_key(task), now, timeout=None)
        if task == JOB_RECOVERY:
            # Starts the clock of tasks without a record, so one that never succeeds turns late.
            for other in intervals:
                cache.add(_key(other), now, timeout=None)
            # Here and not in the health answer, which anyone can request at any rate.
            if late := _late_tasks(_last_runs()):
                logger.warning("Periodic tasks without a recent success: %s", ", ".join(late))
    except Exception as exc:
        logger.warning("Background run not recorded (%s)", type(exc).__name__)


def check_background_work(redis_state: str) -> str:
    """Information only, never part of ``run_checks``: a stopped worker must not take a healthy web
    server out of service. ``redis_state``: ``check_redis``'s answer, so an outage is not waited
    for twice."""
    if redis_state == NOT_CONFIGURED:
        return NOT_CONFIGURED
    if redis_state != OK:
        return UNKNOWN
    try:
        runs = _last_runs()
    except Exception as exc:
        logger.warning("Health check: background work unknown (%s)", type(exc).__name__)
        return UNKNOWN
    if _key(JOB_RECOVERY) not in runs:
        return UNKNOWN
    return LATE if _late_tasks(runs) else OK


def run_checks() -> dict[str, str]:
    return {"database": check_database(), "redis": check_redis()}
