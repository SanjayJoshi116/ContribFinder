"""Return path, PKCE, resuming after refused access and signing out other devices (change
sign-in-flow)."""

import base64
import hashlib
import logging
from datetime import timedelta
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

import pytest
import respx
from django.conf import settings
from django.contrib.sessions.models import Session
from django.test import Client
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import AuditEvent, User
from accounts.views import OAUTH_STATES_SESSION_KEY
from github.models import GitHubAccount
from jobs.models import SyncJob
from services.crypto import decrypt_token
from services.jobs import DISCOVERY, SYNC

from .test_github_auth import (
    CODE,
    IDENTITY,
    TOKEN,
    TOKEN_URL,
    USER_URL,
    callback,
    mock_github_ok,
    start,
)

pytestmark = pytest.mark.django_db

LANDING = f"{settings.FRONTEND_URL}{settings.FRONTEND_SIGNED_IN_PATH}"
LOGOUT_OTHERS = "/api/v1/auth/logout-others"


@pytest.fixture
def returning(user: User) -> User:
    """The GitHub identity of the sign-in helpers, with a completed sync two minutes ago."""
    User.objects.filter(pk=user.pk).update(username=f"gh_{IDENTITY['id']}")
    GitHubAccount.objects.filter(user=user).update(github_id=IDENTITY["id"])
    add_job(user, SYNC, "COMPLETED", minutes_ago=2)
    return user


def add_job(
    user: User, job_type: str, status: str, error_code: str = "", minutes_ago: int = 1
) -> SyncJob:
    when = timezone.now() - timedelta(minutes=minutes_ago)
    job = SyncJob.objects.create(
        user=user, job_type=job_type, status=status, error_code=error_code, completed_at=when
    )
    SyncJob.objects.filter(pk=job.pk).update(created_at=when)
    return job


@pytest.fixture(autouse=True)
def _no_background_work(monkeypatch: pytest.MonkeyPatch) -> None:
    """Jobs are created, never run."""
    monkeypatch.setattr("github.tasks.sync_github_profile.delay", lambda pk: None)


# --- Return path --------------------------------------------------------------------


@pytest.mark.parametrize(
    "path", ["/app/saved", "/app?page=2", "/app/recommendations/12", "/app/search?q=a..b"]
)
@respx.mock
def test_returns_to_the_page(client: Client, returning: User, path: str) -> None:
    mock_github_ok(respx.mock)
    response = callback(client, code=CODE, state=start(client, next=path))
    assert response["Location"] == f"{settings.FRONTEND_URL}{path}"


@pytest.mark.parametrize(
    "path",
    [
        "https://evil.example",
        "//evil.example",
        "/app\\evil",
        "/api/v1/auth/me",
        "/application",
        "/app/../api/v1/auth/me",
        "/app/%2E%2e/api/v1/auth/me",
        "/app/..",
        "/app/a\r\nSet-Cookie: x=1",
        "/app/a\n",
        "/app/" + "a" * 500,
        "",
    ],
)
@respx.mock
def test_any_other_address_is_ignored(client: Client, returning: User, path: str) -> None:
    mock_github_ok(respx.mock)
    response = callback(client, code=CODE, state=start(client, next=path))
    assert response["Location"] == LANDING


def test_the_path_is_not_sent_to_github(client: Client) -> None:
    response = client.get("/api/v1/auth/github", {"next": "/app/saved"})
    assert "saved" not in response["Location"]


@respx.mock
def test_each_tab_returns_to_its_own_page(client: Client, returning: User) -> None:
    mock_github_ok(respx.mock)
    saved, search = start(client, next="/app/saved"), start(client, next="/app/search")
    for state, path in ((saved, "/app/saved"), (search, "/app/search")):
        response = callback(client, code=CODE, state=state)
        assert response["Location"] == f"{settings.FRONTEND_URL}{path}"


def error_params(response) -> dict[str, list[str]]:
    location = urlparse(response["Location"])
    assert location.path == settings.FRONTEND_AUTH_ERROR_PATH
    return parse_qs(location.query)


def test_cancelling_keeps_the_page(client: Client) -> None:
    response = callback(client, error="access_denied", state=start(client, next="/app/saved"))
    assert error_params(response) == {"auth_error": ["cancelled"], "next": ["/app/saved"]}


@respx.mock
def test_a_deactivated_user_keeps_the_page_and_stays_out(client: Client, returning: User) -> None:
    User.objects.filter(pk=returning.pk).update(is_active=False)
    mock_github_ok(respx.mock)
    respx.delete(url__regex=r".*/applications/.*").respond(204)
    response = callback(client, code=CODE, state=start(client, next="/app/saved"))
    assert error_params(response) == {"auth_error": ["failed"], "next": ["/app/saved"]}
    assert client.get("/api/v1/auth/me").status_code == 401


@respx.mock
def test_a_first_sign_in_lands_on_the_normal_page(client: Client) -> None:
    mock_github_ok(respx.mock)
    state = start(client, next="/app/recommendations/12")
    assert callback(client, code=CODE, state=state)["Location"] == LANDING


def test_a_sign_in_from_before_the_update_is_asked_to_try_again(client: Client) -> None:
    state = start(client)
    session = client.session
    session[OAUTH_STATES_SESSION_KEY] = {state: timezone.now().timestamp()}  # the old shape
    session.save()
    assert error_params(callback(client, code=CODE, state=state)) == {
        "auth_error": ["invalid_state"]
    }


# --- PKCE ---------------------------------------------------------------------------


@respx.mock
def test_the_exchange_proves_the_challenge(
    client: Client, caplog: pytest.LogCaptureFixture
) -> None:
    mock_github_ok(respx.mock)
    exchange = respx.post(TOKEN_URL)
    with caplog.at_level(logging.DEBUG):
        started = client.get("/api/v1/auth/github")
        query = parse_qs(urlparse(started["Location"]).query)
        done = callback(client, code=CODE, state=query["state"][0])
    verifier = parse_qs(exchange.calls.last.request.content.decode())["code_verifier"][0]
    digest = hashlib.sha256(verifier.encode()).digest()
    assert query["code_challenge"] == [base64.urlsafe_b64encode(digest).decode().rstrip("=")]
    assert query["code_challenge_method"] == ["S256"]
    assert len(verifier) >= 43
    assert verifier not in started["Location"] + done["Location"] + caplog.text


def test_each_attempt_has_its_own_challenge(client: Client) -> None:
    challenges = {
        parse_qs(urlparse(client.get("/api/v1/auth/github")["Location"]).query)["code_challenge"][0]
        for _ in range(2)
    }
    assert len(challenges) == 2


# --- Resuming after refused access --------------------------------------------------


@pytest.mark.parametrize(
    ("job_type", "error_code", "resumed"),
    [
        (SYNC, "github_auth_invalid", True),
        (DISCOVERY, "github_auth_invalid", True),
        (SYNC, "github_unavailable", False),
        (DISCOVERY, "github_unavailable", False),
    ],
)
@respx.mock
def test_sign_in_resumes_only_what_it_fixes(
    client: Client, returning: User, job_type: str, error_code: str, resumed: bool
) -> None:
    add_job(returning, job_type, "FAILED", error_code)
    mock_github_ok(respx.mock)
    callback(client, code=CODE, state=start(client))
    pending = SyncJob.objects.filter(user=returning, job_type=SYNC, status="PENDING")
    assert pending.exists() is resumed


@respx.mock
def test_an_older_refusal_does_not_start_a_sync(client: Client, returning: User) -> None:
    add_job(returning, SYNC, "FAILED", "github_auth_invalid", minutes_ago=60)
    mock_github_ok(respx.mock)
    callback(client, code=CODE, state=start(client))
    assert not SyncJob.objects.filter(job_type=SYNC, status="PENDING").exists()


# --- Signing out other devices ------------------------------------------------------


def test_other_devices_are_signed_out(signed_in_client: APIClient, user: User) -> None:
    other = Client()
    other.force_login(user)

    assert signed_in_client.post(LOGOUT_OTHERS).status_code == 204

    assert other.get("/api/v1/auth/me").status_code == 401
    assert signed_in_client.get("/api/v1/auth/me").status_code == 200
    assert AuditEvent.objects.filter(action="other_sessions_ended", user=user).exists()
    assert GitHubAccount.objects.filter(user=user).exists()


def test_a_password_account_is_refused() -> None:
    staff = User.objects.create_user("staff", password="staff-password")
    client, other = APIClient(), Client()
    client.force_login(staff)
    other.force_login(staff)

    response = client.post(LOGOUT_OTHERS)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "password_account"
    staff.refresh_from_db()
    assert staff.check_password("staff-password")
    assert other.get("/api/v1/auth/me").status_code == 200
    assert not AuditEvent.objects.filter(action="other_sessions_ended").exists()


def test_signing_out_other_devices_needs_a_session(api_client: APIClient) -> None:
    assert api_client.post(LOGOUT_OTHERS).status_code == 401


def test_signing_out_other_devices_needs_a_csrf_token(csrf_client: APIClient, user: User) -> None:
    csrf_client.force_login(user)
    assert csrf_client.post(LOGOUT_OTHERS).status_code == 403


# --- The session ends a fixed time after the sign-in ----------------------------------


@respx.mock
def test_saving_the_session_never_extends_it(client: Client, returning: User) -> None:
    mock_github_ok(respx.mock)
    callback(client, code=CODE, state=start(client))
    lifetime = client.session.get_expiry_date() - timezone.now()
    assert lifetime <= timedelta(seconds=settings.SESSION_COOKIE_AGE)

    session = client.session
    ends = timezone.now() + timedelta(days=1)  # as if they signed in 13 days ago
    session.set_expiry(ends)
    session.save()
    assert client.post(LOGOUT_OTHERS).status_code == 204
    assert client.session.get_expiry_date() == ends
    start(client)
    assert client.session.get_expiry_date() == ends
    assert Session.objects.get(pk=client.session.session_key).expire_date <= timezone.now() + (
        timedelta(days=1, minutes=1)
    )


# --- A sign-in that fails after GitHub issued a token ----------------------------------


@respx.mock
@pytest.mark.parametrize("fails", ["identity", "linking"])
def test_a_failed_sign_in_revokes_only_its_own_token(
    client: Client, monkeypatch, django_capture_on_commit_callbacks, fails: str
) -> None:
    mock_github_ok(respx.mock)
    if fails == "identity":
        respx.mock.get(USER_URL).respond(500)
    else:

        def broken(*args: object) -> None:
            raise RuntimeError("db gone")

        monkeypatch.setattr("accounts.views.link_github_account", broken)

    with (
        patch("github.tasks.revoke_later.delay") as revoke,
        django_capture_on_commit_callbacks(execute=True),
    ):
        response = callback(client, code=CODE, state=start(client))

    assert "auth_error=failed" in response["Location"]
    encrypted, github_id, grant = revoke.call_args.args
    assert decrypt_token(encrypted) == TOKEN
    assert (github_id, grant) == (None if fails == "identity" else IDENTITY["id"], False)
