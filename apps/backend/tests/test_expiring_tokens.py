"""GitHub tokens that expire: storing, renewing and revoking them (change
expiring-github-tokens)."""

import json
import logging
import threading
import uuid
from datetime import timedelta
from typing import cast
from unittest.mock import patch
from urllib.parse import parse_qs

import httpx
import pytest
import respx
from celery.exceptions import Retry
from cryptography.fernet import Fernet
from django.contrib.admin.sites import site
from django.db import connection
from django.test import Client, override_settings
from django.utils import timezone

from accounts.models import AuditEvent, User
from github.models import GitHubAccount
from github.tasks import revoke_later
from services import accounts as account_services
from services.crypto import decrypt_token, encrypt_token
from services.github import credentials, oauth
from services.github.accounts import credential_fields
from services.github.client import PUBLIC_SCOPE, GitHubClient
from services.github.errors import (
    GitHubAuthError,
    GitHubClientError,
    GitHubRateLimited,
    GitHubTransientError,
)

from .factories import GitHubAccountFactory
from .test_github_auth import (
    APP_TOKEN_URL,
    CODE,
    GRANT_URL,
    TOKEN_URL,
    _assert_auth_error_redirect,
    callback,
    mock_github_ok,
    start,
)

pytestmark = pytest.mark.django_db

OLD, OLD_REFRESH = "gho_oldaccess00000000000000", "ghr_oldrefresh0000000000000"
NEW, NEW_REFRESH = "gho_newaccess00000000000000", "ghr_newrefresh0000000000000"
RENEWED = {
    "access_token": NEW,
    "expires_in": 28800,
    "refresh_token": NEW_REFRESH,
    "refresh_token_expires_in": 15897600,
    "scope": "",
    "token_type": "bearer",
}
LANGUAGES = "https://api.github.com/repos/o/r/languages"


def make_account(*, expires_in: timedelta | None = timedelta(hours=-1), **fields) -> GitHubAccount:
    """An account whose access token expired an hour ago, unless told otherwise."""
    now = timezone.now()
    values = {
        "token": OLD,
        "token_expires_at": None if expires_in is None else now + expires_in,
        "refresh_token_encrypted": encrypt_token(OLD_REFRESH),
        "refresh_token_expires_at": now + timedelta(days=100),
    }
    return cast(GitHubAccount, GitHubAccountFactory(**{**values, **fields}))


def stored(account: GitHubAccount) -> tuple[str, str]:
    account.refresh_from_db()
    refresh = account.refresh_token_encrypted
    return decrypt_token(account.access_token_encrypted), decrypt_token(refresh) if refresh else ""


def answer_by_token(request: httpx.Request) -> httpx.Response:
    """GitHub after a renewal: only the new token works."""
    if request.headers["Authorization"] == f"Bearer {NEW}":
        return httpx.Response(200, json={"Go": 5})
    return httpx.Response(401)


def assert_no_tokens(text: str) -> None:
    for secret in (OLD, OLD_REFRESH, NEW, NEW_REFRESH):
        assert secret not in text


# --- Sign-in ------------------------------------------------------------------------


@respx.mock
def test_sign_in_stores_an_expiring_credential_encrypted(
    client: Client, caplog: pytest.LogCaptureFixture
) -> None:
    mock_github_ok(respx.mock)
    respx.post(TOKEN_URL).respond(200, json=RENEWED)
    before = timezone.now()
    with caplog.at_level(logging.DEBUG), patch("services.accounts.start_work_after_sign_in"):
        callback(client, code=CODE, state=start(client))

    account = GitHubAccount.objects.get()
    assert stored(account) == (NEW, NEW_REFRESH)
    assert_no_tokens(account.access_token_encrypted + account.refresh_token_encrypted)
    assert account.token_expires_at is not None and account.refresh_token_expires_at is not None
    lifetime = account.token_expires_at - before
    assert timedelta(hours=7, minutes=59) < lifetime < timedelta(hours=8, minutes=1)
    assert account.refresh_token_expires_at > before + timedelta(days=180)
    assert_no_tokens(caplog.text + client.get("/api/v1/auth/me").text)


@respx.mock
def test_a_later_sign_in_without_expiry_clears_the_old_values(client: Client) -> None:
    account = make_account(github_id=424242, refresh_claim=uuid.uuid4())
    User.objects.filter(pk=account.user.pk).update(username="gh_424242")
    mock_github_ok(respx.mock)
    with patch("services.accounts.start_work_after_sign_in"):
        callback(client, code=CODE, state=start(client))
    account.refresh_from_db()
    assert account.refresh_token_encrypted == ""
    assert (account.token_expires_at, account.refresh_token_expires_at) == (None, None)
    assert account.refresh_claim is None


@respx.mock
def test_an_unreadable_lifetime_is_a_failed_exchange(client: Client) -> None:
    mock_github_ok(respx.mock)
    respx.post(TOKEN_URL).respond(200, json={**RENEWED, "expires_in": "soon"})
    _assert_auth_error_redirect(callback(client, code=CODE, state=start(client)), "failed")
    assert not GitHubAccount.objects.exists()


def test_the_admin_and_reprs_never_show_the_refresh_token() -> None:
    assert "refresh_token_encrypted" in (site._registry[GitHubAccount].exclude or ())
    assert_no_tokens(repr(oauth.TokenResult.from_api(RENEWED)))
    assert_no_tokens(repr(credentials.Credential(NEW, 0)))


# --- The renewal request ------------------------------------------------------------


@respx.mock
def test_refresh_sends_the_refresh_grant() -> None:
    route = respx.post(TOKEN_URL).respond(200, json=RENEWED)
    assert oauth.refresh_access_token(OLD_REFRESH).access_token == NEW
    sent = parse_qs(route.calls.last.request.content.decode())
    assert sent["grant_type"] == ["refresh_token"]
    assert sent["refresh_token"] == [OLD_REFRESH]


@pytest.mark.parametrize(
    ("answer", "error"),
    [
        (httpx.Response(200, json={"error": "bad_refresh_token"}), GitHubAuthError),
        (httpx.Response(200, json={"error": "incorrect_client_credentials"}), GitHubClientError),
        (httpx.Response(200, json={}), GitHubClientError),
        (httpx.Response(200, json=[]), GitHubClientError),
        (httpx.Response(200, text="<html>"), GitHubClientError),
        (httpx.Response(200, json={**RENEWED, "expires_in": "soon"}), GitHubClientError),
        (httpx.Response(502), GitHubTransientError),
        (httpx.Response(429, headers={"Retry-After": "60"}), GitHubRateLimited),
        (httpx.ConnectTimeout("slow"), GitHubTransientError),
    ],
)
@respx.mock
def test_refresh_errors(answer: httpx.Response | Exception, error: type[Exception]) -> None:
    if isinstance(answer, Exception):
        respx.post(TOKEN_URL).mock(side_effect=answer)
    else:
        respx.post(TOKEN_URL).mock(return_value=answer)
    with pytest.raises(error) as caught:
        oauth.refresh_access_token(OLD_REFRESH)
    assert_no_tokens(str(caught.value))


# --- Renewing before use ------------------------------------------------------------


@pytest.mark.parametrize("left", [timedelta(hours=-1), timedelta(minutes=4)])
@respx.mock
def test_an_expired_or_nearly_expired_token_is_renewed(left: timedelta) -> None:
    account = make_account(expires_in=left)
    respx.post(TOKEN_URL).respond(200, json=RENEWED)
    respx.get(LANGUAGES).mock(side_effect=answer_by_token)
    with GitHubClient.for_user(account.user) as client:
        assert client.get_languages("o/r") == {"Go": 5}
    assert stored(account) == (NEW, NEW_REFRESH)
    assert account.token_expires_at is not None
    assert account.token_expires_at > timezone.now() + timedelta(hours=7)
    assert account.refresh_claim is None


@pytest.mark.parametrize("left", [None, timedelta(hours=2)])
@respx.mock
def test_a_token_that_is_still_good_is_used_as_it_is(left: timedelta | None) -> None:
    account = make_account(expires_in=left)
    assert credentials.usable_credential(account.user.pk).token == OLD
    assert not respx.calls


@respx.mock
def test_an_expired_token_without_a_refresh_token_is_left_to_github() -> None:
    account = make_account(refresh_token_encrypted="")
    assert credentials.usable_credential(account.user.pk).token == OLD


@respx.mock
def test_a_very_short_lifetime_does_not_renew_forever() -> None:
    account = make_account()
    route = respx.post(TOKEN_URL).respond(200, json={**RENEWED, "expires_in": 10})
    assert credentials.usable_credential(account.user.pk).token == NEW
    assert route.call_count == 1


@respx.mock
def test_an_expired_refresh_token_asks_for_sign_in_without_a_request() -> None:
    account = make_account(refresh_token_expires_at=timezone.now() - timedelta(days=1))
    with pytest.raises(GitHubAuthError):
        credentials.usable_credential(account.user.pk)
    assert not respx.calls


@pytest.mark.parametrize(
    ("answer", "error"),
    [
        (httpx.Response(200, json={"error": "bad_refresh_token"}), GitHubAuthError),
        (httpx.Response(503), GitHubTransientError),
    ],
)
@respx.mock
def test_a_failed_renewal_keeps_the_credential_and_frees_the_claim(
    answer: httpx.Response, error: type[Exception]
) -> None:
    account = make_account()
    respx.post(TOKEN_URL).mock(return_value=answer)
    with pytest.raises(error):
        credentials.usable_credential(account.user.pk)
    assert stored(account) == (OLD, OLD_REFRESH)
    assert account.refresh_claim is None


# --- One renewal at a time ----------------------------------------------------------


@respx.mock
def test_waits_for_another_renewal_and_uses_its_token() -> None:
    account = make_account(refresh_claim=uuid.uuid4(), refresh_claimed_at=timezone.now())

    def other_job_finishes(seconds: float) -> None:
        fields = credential_fields(oauth.TokenResult.from_api(RENEWED))
        GitHubAccount.objects.filter(pk=account.pk).update(**fields)

    with patch("services.github.credentials.time.sleep", side_effect=other_job_finishes):
        assert credentials.usable_credential(account.user.pk).token == NEW
    assert not respx.calls


def test_gives_up_waiting_as_a_temporary_failure() -> None:
    account = make_account(refresh_claim=uuid.uuid4(), refresh_claimed_at=timezone.now())
    with (
        patch("services.github.credentials.time.monotonic", side_effect=[0, 1000]),
        pytest.raises(GitHubTransientError),
    ):
        credentials.usable_credential(account.user.pk)


@respx.mock
def test_a_claim_left_by_a_dead_worker_is_taken_over() -> None:
    long_ago = timezone.now() - timedelta(minutes=10)
    account = make_account(refresh_claim=uuid.uuid4(), refresh_claimed_at=long_ago)
    respx.post(TOKEN_URL).respond(200, json=RENEWED)
    assert credentials.usable_credential(account.user.pk).token == NEW


@pytest.mark.django_db(transaction=True)
@respx.mock
def test_two_jobs_at_once_renew_once() -> None:
    account = make_account()
    both = threading.Barrier(2)
    route = respx.post(TOKEN_URL).respond(200, json=RENEWED)
    tokens: list[str] = []

    def job() -> None:
        try:
            both.wait(timeout=10)
            tokens.append(credentials.usable_credential(account.user.pk).token)
        finally:
            connection.close()

    with patch.object(credentials, "POLL_SECONDS", 0.05):
        threads = [threading.Thread(target=job) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)
    assert tokens == [NEW, NEW]
    assert route.call_count == 1


# --- The row changes during the renewal ---------------------------------------------


def _during_renewal(change) -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        change()
        return httpx.Response(200, json=RENEWED)

    respx.post(TOKEN_URL).mock(side_effect=answer)


@respx.mock
def test_a_sign_in_during_the_renewal_wins(django_capture_on_commit_callbacks) -> None:
    account = make_account()
    signed_in = oauth.TokenResult("gho_signedinagain0000000000", "")
    _during_renewal(
        lambda: GitHubAccount.objects.filter(pk=account.pk).update(**credential_fields(signed_in))
    )
    token_route = respx.delete(APP_TOKEN_URL).respond(204)
    with django_capture_on_commit_callbacks(execute=True):
        token = credentials.usable_credential(account.user.pk).token
    assert token == signed_in.access_token
    assert stored(account) == (signed_in.access_token, "")
    assert json.loads(token_route.calls.last.request.content) == {"access_token": NEW}


@respx.mock
def test_a_disconnect_during_the_renewal_stores_nothing(
    django_capture_on_commit_callbacks,
) -> None:
    account = make_account()
    _during_renewal(lambda: GitHubAccount.objects.filter(pk=account.pk).delete())
    grant = respx.delete(GRANT_URL).respond(204)
    with django_capture_on_commit_callbacks(execute=True), pytest.raises(GitHubAuthError):
        credentials.usable_credential(account.user.pk)
    assert not GitHubAccount.objects.exists()
    assert json.loads(grant.calls.last.request.content) == {"access_token": NEW}


@respx.mock
def test_a_key_rotation_during_the_renewal_does_not_lose_it() -> None:
    account = make_account()
    _during_renewal(
        lambda: GitHubAccount.objects.filter(pk=account.pk).update(
            access_token_encrypted=encrypt_token(OLD)  # other ciphertext, same token
        )
    )
    assert credentials.usable_credential(account.user.pk).token == NEW
    assert stored(account) == (NEW, NEW_REFRESH)


# --- A token refused during a job ---------------------------------------------------


@pytest.mark.parametrize("scope", [None, PUBLIC_SCOPE])
@respx.mock
def test_a_token_another_job_renewed_is_replaced(scope: str | None) -> None:
    account = make_account(expires_in=timedelta(hours=2))
    route = respx.get(LANGUAGES).mock(side_effect=answer_by_token)
    with GitHubClient.for_user(account.user, cache_scope=scope) as client:
        fields = credential_fields(oauth.TokenResult.from_api(RENEWED))
        GitHubAccount.objects.filter(pk=account.pk).update(**fields)
        assert client.get_languages("o/r") == {"Go": 5}
        assert client.get_languages("o/r") == {"Go": 5}  # goes on with the new token
    assert route.call_count == 3


@respx.mock
def test_a_revoked_access_ends_after_one_renewal_attempt() -> None:
    account = make_account(expires_in=timedelta(hours=2))
    request = respx.get(LANGUAGES).respond(401)
    renewal = respx.post(TOKEN_URL).respond(200, json={"error": "bad_refresh_token"})
    with GitHubClient.for_user(account.user) as client, pytest.raises(GitHubAuthError):
        client.get_languages("o/r")
    assert (request.call_count, renewal.call_count) == (1, 1)


@respx.mock
def test_a_second_refusal_is_final() -> None:
    account = make_account(expires_in=timedelta(hours=2))
    request = respx.get(LANGUAGES).respond(401)
    renewal = respx.post(TOKEN_URL).respond(200, json=RENEWED)
    with GitHubClient.for_user(account.user) as client, pytest.raises(GitHubAuthError):
        client.get_languages("o/r")
    assert (request.call_count, renewal.call_count) == (2, 1)


@respx.mock
def test_a_token_without_expiry_is_not_repeated() -> None:
    account = make_account(expires_in=None, refresh_token_encrypted="")
    request = respx.get(LANGUAGES).respond(401)
    with GitHubClient.for_user(account.user) as client, pytest.raises(GitHubAuthError):
        client.get_languages("o/r")
    assert request.call_count == 1


@respx.mock
def test_the_app_client_never_renews() -> None:
    make_account()
    request = respx.get(LANGUAGES).respond(401)
    with GitHubClient.for_app() as client, pytest.raises(GitHubAuthError):
        client.get_languages("o/r")
    assert request.call_count == 1


# --- Revoking an expired credential -------------------------------------------------


@pytest.mark.parametrize("leave", ["disconnect_github", "delete_account"])
@respx.mock
def test_leaving_renews_an_expired_token_then_revokes(
    leave: str, rf, django_capture_on_commit_callbacks, caplog: pytest.LogCaptureFixture
) -> None:
    account = make_account()
    respx.post(TOKEN_URL).respond(200, json=RENEWED)
    grant = respx.delete(GRANT_URL).respond(204)
    with caplog.at_level(logging.DEBUG), django_capture_on_commit_callbacks(execute=True):
        getattr(account_services, leave)(account.user, rf.post("/"))
    assert json.loads(grant.calls.last.request.content) == {"access_token": NEW}
    assert not AuditEvent.objects.filter(action="github_revocation_failed").exists()
    assert_no_tokens(caplog.text)


@respx.mock
def test_a_token_that_is_still_good_is_revoked_directly() -> None:
    grant = respx.delete(GRANT_URL).respond(204)
    in_an_hour = (timezone.now() + timedelta(hours=1)).isoformat()
    args = (encrypt_token(OLD), 1, True, encrypt_token(OLD_REFRESH), in_an_hour)
    revoke_later.apply(args=args, throw=True)
    assert json.loads(grant.calls.last.request.content) == {"access_token": OLD}


def expired_args(github_id: int = 1, grant: bool = True) -> tuple[str, int, bool, str, str]:
    an_hour_ago = (timezone.now() - timedelta(hours=1)).isoformat()
    return encrypt_token(OLD), github_id, grant, encrypt_token(OLD_REFRESH), an_hour_ago


@respx.mock
def test_a_replaced_expired_token_is_renewed_and_only_it_is_revoked() -> None:
    account = make_account(token="gho_signedinagain0000000000", expires_in=timedelta(hours=8))
    respx.post(TOKEN_URL).respond(200, json=RENEWED)
    token_route = respx.delete(APP_TOKEN_URL).respond(204)
    revoke_later.apply(args=expired_args(account.github_id, grant=False), throw=True)
    assert json.loads(token_route.calls.last.request.content) == {"access_token": NEW}


@respx.mock
def test_a_token_still_stored_is_neither_renewed_nor_revoked() -> None:
    account = make_account()
    revoke_later.apply(args=expired_args(account.github_id), throw=True)
    assert not respx.calls


@respx.mock
@override_settings(CELERY_TASK_ALWAYS_EAGER=False)  # with a worker; eager mode never retries
def test_a_retry_after_the_renewal_carries_the_new_pair() -> None:
    respx.post(TOKEN_URL).respond(200, json=RENEWED)
    respx.delete(GRANT_URL).respond(502)
    with patch.object(revoke_later, "retry", side_effect=Retry()) as retry, pytest.raises(Retry):
        revoke_later.apply(args=expired_args(), throw=True)
    encrypted, github_id, grant, refresh, expires_at = retry.call_args.kwargs["args"]
    assert (decrypt_token(encrypted), decrypt_token(refresh)) == (NEW, NEW_REFRESH)
    assert (github_id, grant) == (1, True)
    assert expires_at > timezone.now().isoformat()
    assert_no_tokens(str(retry.call_args))


@respx.mock
def test_a_refused_refresh_token_is_a_recorded_failure() -> None:
    respx.post(TOKEN_URL).respond(200, json={"error": "bad_refresh_token"})
    revoke_later.apply(args=expired_args(), throw=True)
    event = AuditEvent.objects.get(action="github_revocation_failed")
    assert event.metadata == {"reason": "github_auth_invalid"}


@respx.mock
def test_a_removed_key_skips_the_renewal(caplog: pytest.LogCaptureFixture) -> None:
    args = expired_args()
    with override_settings(TOKEN_ENCRYPTION_KEYS=[Fernet.generate_key().decode()]):
        revoke_later.apply(args=args, throw=True)
    assert "encryption key was removed" in caplog.text
    assert not respx.calls
