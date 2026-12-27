"""How long a session lasts, and who can have one (specs: github-authentication "Session length",
recommendation-engine "Recommendation freshness", repository-analysis "Background refresh").

A session never outlives its user's ``last_login`` by more than ``SESSION_COOKIE_AGE``: signing in
sets it, and a renewal moves both. Background work relies on that (``users_with_session``); the
exact sign-in times are in the audit trail.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from django.conf import settings
from django.contrib.sessions.backends.base import SessionBase
from django.db.models import QuerySet

from accounts.models import User

SIGNED_IN_AT_KEY = "signed_in_at"
RENEW_EVERY = timedelta(days=1)


def start(session: SessionBase, now: datetime) -> None:
    """Give a new session its end. A fixed time: saving the session later (another sign-in
    started, other devices signed out) must not extend it; only ``renew`` does."""
    session[SIGNED_IN_AT_KEY] = now.timestamp()
    session.set_expiry(now + timedelta(seconds=settings.SESSION_COOKIE_AGE))


def renew(session: SessionBase, user: User, now: datetime) -> None:
    """Extend a session in use, at most once a day and never past ``SESSION_MAX_AGE_SECONDS``
    after its sign-in. One without a sign-in time (staff password sign-in, or from before
    renewals) keeps its end."""
    signed_in_at = session.get(SIGNED_IN_AT_KEY)
    if signed_in_at is None:
        return
    limit = datetime.fromtimestamp(signed_in_at, now.tzinfo) + timedelta(
        seconds=settings.SESSION_MAX_AGE_SECONDS
    )
    end = min(now + timedelta(seconds=settings.SESSION_COOKIE_AGE), limit)
    if end - session.get_expiry_date() < RENEW_EVERY:
        return
    # First: if saving the session fails, background work only runs a little longer than needed.
    User.objects.filter(pk=user.pk).update(last_login=now)
    session.set_expiry(end)


def users_with_session(now: datetime) -> QuerySet[User]:
    """Active users who can have a valid session: signed in, or renewed, within its lifetime."""
    oldest = now - timedelta(seconds=settings.SESSION_COOKIE_AGE)
    return User.objects.filter(is_active=True, last_login__gte=oldest)
