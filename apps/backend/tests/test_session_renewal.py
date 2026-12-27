"""Using the app renews the session, up to a fixed limit (change session-renewal)."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import pytest
import respx
from django.contrib.sessions.models import Session
from django.test import Client, override_settings
from django.utils import timezone

from accounts.models import User
from core.checks import sync_github_config_check
from e2e.builders import add_candidate, make_candidate_repo
from services import sessions
from services.ranking import freshness
from services.repositories import backlog

from .checks_helpers import ids
from .shared_fixtures import make_developer
from .test_github_auth import CODE, callback, mock_github_ok, start

pytestmark = pytest.mark.django_db

ME = "/api/v1/auth/me"
DAY = timedelta(days=1)
SECOND = timedelta(seconds=30)  # time a test may take


def signed_in(client: Client, user: User, *, ago: timedelta, renewed_ago: timedelta) -> datetime:
    """A session started ``ago`` and last renewed ``renewed_ago``. Returns its end."""
    now = timezone.now()
    client.force_login(user)
    User.objects.filter(pk=user.pk).update(last_login=now - renewed_ago)
    session = client.session
    sessions.start(session, now - ago)
    end = now - renewed_ago + 14 * DAY
    session.set_expiry(end)
    session.save()
    return end


def last_login(user: User) -> datetime:
    user.refresh_from_db()
    assert user.last_login is not None
    return user.last_login


def test_using_the_app_renews_the_session_and_its_cookie(client: Client, user: User) -> None:
    signed_in(client, user, ago=10 * DAY, renewed_ago=10 * DAY)

    response = client.get(ME)

    assert response.status_code == 200
    expected = timezone.now() + 14 * DAY
    assert abs(client.session.get_expiry_date() - expected) < SECOND
    stored = Session.objects.get(pk=client.session.session_key)
    assert abs(stored.expire_date - expected) < SECOND
    max_age = int(response.cookies["sessionid"]["max-age"])
    assert abs(max_age - (14 * DAY).total_seconds()) < SECOND.total_seconds()
    assert timezone.now() - last_login(user) < SECOND


@pytest.mark.parametrize(
    ("renewed_ago", "renewed"),
    [(timedelta(hours=3), False), (DAY - timedelta(minutes=5), False), (DAY, True)],
)
def test_at_most_once_a_day(
    client: Client, user: User, renewed_ago: timedelta, renewed: bool
) -> None:
    end = signed_in(client, user, ago=5 * DAY, renewed_ago=renewed_ago)
    before = last_login(user)

    response = client.get(ME)

    assert (client.session.get_expiry_date() > end) is renewed
    assert (last_login(user) > before) is renewed
    assert ("sessionid" in response.cookies) is renewed


def test_never_past_the_limit(client: Client, user: User) -> None:
    signed_in(client, user, ago=85 * DAY, renewed_ago=10 * DAY)  # ends in 4 days
    client.get(ME)
    end = client.session.get_expiry_date()
    assert abs(end - (timezone.now() + 5 * DAY)) < SECOND
    client.get(ME)
    assert client.session.get_expiry_date() == end


def test_an_unused_session_ends(client: Client, user: User) -> None:
    signed_in(client, user, ago=15 * DAY, renewed_ago=15 * DAY)
    assert client.get(ME).status_code == 401


def test_a_session_without_a_sign_in_time_keeps_its_end(client: Client, user: User) -> None:
    end = signed_in(client, user, ago=10 * DAY, renewed_ago=10 * DAY)
    session = client.session
    del session[sessions.SIGNED_IN_AT_KEY]
    session.save()
    assert client.get(ME).status_code == 200
    assert client.session.get_expiry_date() == end


def test_other_requests_do_not_renew(client: Client, user: User) -> None:
    end = signed_in(client, user, ago=10 * DAY, renewed_ago=10 * DAY)
    assert client.get("/api/v1/sync/versions").status_code == 200
    assert client.post("/api/v1/auth/logout-others").status_code == 204
    assert client.session.get_expiry_date() == end


@respx.mock
def test_the_sign_in_records_its_time(client: Client) -> None:
    mock_github_ok(respx.mock)
    callback(client, code=CODE, state=start(client))
    signed_in_at = client.session[sessions.SIGNED_IN_AT_KEY]
    assert abs(signed_in_at - timezone.now().timestamp()) < SECOND.total_seconds()


def test_logging_out_during_a_renewal_wins(
    client: Client, user: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    signed_in(client, user, ago=10 * DAY, renewed_ago=10 * DAY)
    renew = sessions.renew

    def logged_out_meanwhile(*args: Any) -> None:
        renew(*args)
        Session.objects.all().delete()

    monkeypatch.setattr(sessions, "renew", logged_out_meanwhile)
    assert client.get(ME).status_code == 400
    assert not Session.objects.exists()


def test_background_work_covers_a_renewed_session(client: Client, user: User) -> None:
    developer = make_developer(user)
    stale = make_candidate_repo(1, lifecycle="stale")
    add_candidate(developer, stale)
    signed_in(client, user, ago=20 * DAY, renewed_ago=2 * DAY)
    User.objects.filter(pk=user.pk).update(last_login=timezone.now() - 20 * DAY)
    assert freshness.due_profiles() == []
    assert backlog.queue_batch(timezone.now()) == []

    client.get(ME)

    assert freshness.due_profiles() == [developer]
    assert backlog.queue_batch(timezone.now()) == [(stale.pk, "all")]


def test_the_limit_is_not_below_the_session_length() -> None:
    with override_settings(SESSION_COOKIE_AGE=1000, SESSION_MAX_AGE_SECONDS=999):
        assert ids(sync_github_config_check()) == ["core.E052"]
    with override_settings(SESSION_COOKIE_AGE=1000, SESSION_MAX_AGE_SECONDS=1000):
        assert sync_github_config_check() == []
