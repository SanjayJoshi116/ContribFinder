import functools
import logging
from datetime import timedelta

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

# When the periodic job recovery last ran: beat sent it and a worker took it. No expiry, so a
# worker that is down for long stays late instead of turning unknown.
_LAST_RUN_KEY = "health:background_work"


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


def record_background_run() -> None:
    """A sign of life of beat and the worker. Never raises: the run itself matters more."""
    try:
        cache.set(_LAST_RUN_KEY, timezone.now(), timeout=None)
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
        last_run = cache.get(_LAST_RUN_KEY)
    except Exception as exc:
        logger.warning("Health check: background work unknown (%s)", type(exc).__name__)
        return UNKNOWN
    if last_run is None:
        return UNKNOWN
    # One missed run is normal: a run that waited for a whole interval expires.
    allowed = timedelta(seconds=3 * settings.JOB_RECOVERY_INTERVAL_SECONDS)
    return OK if timezone.now() - last_run <= allowed else LATE


def run_checks() -> dict[str, str]:
    return {"database": check_database(), "redis": check_redis()}
