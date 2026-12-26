import logging
from importlib import import_module

from celery import shared_task
from django.conf import settings
from django.utils import timezone

from services import audit

logger = logging.getLogger(__name__)


@shared_task(name="accounts.clear_expired_sessions")
def clear_expired_sessions() -> None:
    """Delete expired sessions (every anonymous sign-in start stores one); the configured
    engine's own cleanup, as `manage.py clearsessions` runs it."""
    import_module(settings.SESSION_ENGINE).SessionStore.clear_expired()


@shared_task(name="accounts.apply_audit_retention")
def apply_audit_retention() -> None:
    """Beat: drop audit data older than its retention periods."""
    counts = audit.apply_retention(timezone.now())
    logger.info(
        "Audit retention: %s failed sign-ins deleted, %s address hashes cleared",
        counts["deleted"],
        counts["cleared"],
    )
