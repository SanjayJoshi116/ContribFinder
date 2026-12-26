"""Staff changes to users, audit retention, key rotation and idle users (change
account-operations)."""

from datetime import timedelta
from io import StringIO
from typing import cast
from unittest.mock import patch

import pytest
import respx
from cryptography.fernet import Fernet
from django.conf import settings as django_settings
from django.contrib.admin.models import LogEntry
from django.core.management import call_command
from django.db import connection
from django.test import Client, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditEvent, User
from accounts.tasks import apply_audit_retention
from core.checks import sync_github_config_check
from github.models import GitHubAccount
from jobs.models import SyncJob
from services import accounts
from services.crypto import decrypt_token, encrypt_token
from services.ranking import freshness

from .checks_helpers import ids
from .factories import GitHubAccountFactory
from .shared_fixtures import make_developer
from .test_github_auth import CODE, IDENTITY, callback, mock_github_ok, start

pytestmark = pytest.mark.django_db

USERS = "admin:accounts_user_changelist"


def change_url(user: User) -> str:
    return reverse("admin:accounts_user_change", args=[user.pk])


def run_action(client: Client, action: str, *users: User) -> None:
    data = {"action": action, "_selected_action": [u.pk for u in users]}
    assert client.post(reverse(USERS), data).status_code == 302


# --- Staff changes ------------------------------------------------------------------


def test_staff_cannot_delete_a_github_user(admin_client: Client, user: User) -> None:
    delete = reverse("admin:accounts_user_delete", args=[user.pk])
    assert admin_client.post(delete, {"post": "yes"}).status_code == 403
    admin_client.post(
        reverse(USERS), {"action": "delete_selected", "_selected_action": [user.pk], "post": "yes"}
    )
    assert User.objects.filter(pk=user.pk).exists()
    assert "delete_selected" not in admin_client.get(reverse(USERS)).content.decode()


def test_staff_cannot_rename_or_switch_off_a_github_user(admin_client: Client, user: User) -> None:
    name = user.username
    form = admin_client.get(change_url(user)).context["adminform"].form
    assert not {"username", "is_active"} & set(form.fields)
    data = {k: v for k, v in form.initial.items() if v is not None and k in form.fields}
    data |= {"username": "renamed", "first_name": "Changed"}
    for field in ("last_login", "date_joined"):  # split date and time widgets
        value = data.pop(field, None)
        if value:
            data |= {f"{field}_0": f"{value:%Y-%m-%d}", f"{field}_1": f"{value:%H:%M:%S}"}
    data = {k: v for k, v in data.items() if v is not False and v != []}
    assert admin_client.post(change_url(user), data).status_code == 302
    user.refresh_from_db()
    assert (user.username, user.is_active, user.first_name) == (name, True, "Changed")


def test_a_staff_account_stays_editable(admin_client: Client) -> None:
    other = User.objects.create_user("colleague", password="colleague-password")
    fields = admin_client.get(change_url(other)).context["adminform"].form.fields
    assert {"username", "is_active"} <= set(fields)
    delete = reverse("admin:accounts_user_delete", args=[other.pk])
    assert admin_client.post(delete, {"post": "yes"}).status_code == 302
    assert not User.objects.filter(pk=other.pk).exists()


# --- Deactivating -------------------------------------------------------------------


def test_deactivating_stops_everything_and_keeps_the_data(
    admin_client: Client, user: User, django_capture_on_commit_callbacks
) -> None:
    profile = make_developer(user)
    job = SyncJob.objects.create(
        user=user, job_type=SyncJob.JobType.GITHUB_PROFILE_SYNC, status="RUNNING"
    )
    theirs = Client()
    theirs.force_login(user)

    with (
        patch("github.tasks.revoke_later.delay") as revoke,
        django_capture_on_commit_callbacks(execute=True),
    ):
        run_action(admin_client, "deactivate", user)

    job.refresh_from_db()
    user.refresh_from_db()
    assert (job.status, user.is_active) == ("CANCELLED", False)
    assert not GitHubAccount.objects.filter(user=user).exists()
    revoke.assert_called_once()
    assert theirs.get("/api/v1/auth/me").status_code == 401
    assert type(profile).objects.filter(pk=profile.pk).exists()
    event = AuditEvent.objects.get(action="account_deactivated")
    assert (event.user, event.ip_hash) == (user, "")
    assert event.metadata == {"revocation": "queued", "via": "admin"}
    assert LogEntry.objects.filter(object_id=str(user.pk), user__username="admin").exists()


@respx.mock
def test_a_reactivated_user_signs_in_to_the_same_account(
    admin_client: Client, client: Client
) -> None:
    user = User.objects.create(username=f"gh_{IDENTITY['id']}", is_active=False)
    run_action(admin_client, "reactivate", user)
    assert AuditEvent.objects.filter(action="account_reactivated", user=user).exists()
    assert not GitHubAccount.objects.exists()

    mock_github_ok(respx.mock)
    with patch("services.accounts.start_work_after_sign_in"):
        callback(client, code=CODE, state=start(client))
    assert client.get("/api/v1/auth/me").json()["id"] == user.pk


def test_an_old_session_does_not_come_back_with_reactivation(user: User) -> None:
    theirs = Client()
    theirs.force_login(user)
    accounts.deactivate_user(user)
    accounts.reactivate_user(user)
    assert theirs.get("/api/v1/auth/me").status_code == 401


def test_deactivating_a_disconnected_user_queues_nothing(
    django_capture_on_commit_callbacks,
) -> None:
    user = User.objects.create(username="gh_5")
    with (
        patch("github.tasks.revoke_later.delay") as revoke,
        django_capture_on_commit_callbacks(execute=True),
    ):
        accounts.deactivate_user(user)
    revoke.assert_not_called()
    event = AuditEvent.objects.get(action="account_deactivated")
    assert event.metadata["revocation"] == "not_connected"


@pytest.mark.parametrize("leave", ["deactivate", "disconnect", "delete_account", "delete_data"])
def test_ending_a_connection_locks_the_user_first(user: User, rf, leave: str) -> None:
    """A sign-in holds the user's lock while it stores a credential, and a renewal writes the
    account row: neither may slip in between reading the credential and deleting it."""
    request = rf.post("/")
    with CaptureQueriesContext(connection) as captured:
        match leave:
            case "deactivate":
                accounts.deactivate_user(user)
            case "disconnect":
                accounts.disconnect_github(user, request)
            case "delete_account":
                accounts.delete_account(user, request)
            case _:
                accounts.delete_github_data(user, request)
    locks = [q["sql"] for q in captured if " FOR " in q["sql"] and "UPDATE" in q["sql"]]
    assert '"accounts_user"' in locks[0] and "FOR NO KEY UPDATE" in locks[0]
    read = [q["sql"] for q in captured if q["sql"].startswith('SELECT "github_githubaccount"')]
    if leave != "delete_data":  # keeps the connection
        assert "FOR UPDATE" in read[0]


def test_a_failing_audit_write_changes_nothing(user: User) -> None:
    with (
        patch("services.audit.record", side_effect=RuntimeError("audit down")),
        pytest.raises(RuntimeError),
    ):
        accounts.deactivate_user(user)
    user.refresh_from_db()
    assert user.is_active
    assert GitHubAccount.objects.filter(user=user).exists()


def test_the_actions_leave_staff_accounts_alone(admin_client: Client) -> None:
    other = User.objects.create_user("colleague", password="colleague-password")
    run_action(admin_client, "deactivate", other)
    other.refresh_from_db()
    assert other.is_active and other.has_usable_password()


# --- Idle users ---------------------------------------------------------------------


@pytest.fixture
def due_user(user: User) -> User:
    """A developer who is due: recommendations left from a pool that is now empty."""
    from .test_data_versions import repo
    from .test_models_phase5 import make_recommendation

    make_recommendation(make_developer(user), repo(1, timezone.now()))
    SyncJob.objects.create(
        user=user,
        job_type=SyncJob.JobType.GITHUB_PROFILE_SYNC,
        status="COMPLETED",
        completed_at=timezone.now(),
    )
    assert len(freshness.due_profiles()) == 1
    return user


def signed_in_ago(user: User, seconds: int | None) -> None:
    when = None if seconds is None else timezone.now() - timedelta(seconds=seconds)
    User.objects.filter(pk=user.pk).update(last_login=when)


def test_the_sweep_covers_only_users_who_can_have_a_session(due_user: User, settings) -> None:
    settings.SESSION_COOKIE_AGE = 1000
    signed_in_ago(due_user, 900)
    assert len(freshness.due_profiles()) == 1
    signed_in_ago(due_user, 1001)
    assert freshness.due_profiles() == []
    signed_in_ago(due_user, None)
    assert freshness.due_profiles() == []


def test_the_sweep_skips_deactivated_users(due_user: User) -> None:
    User.objects.filter(pk=due_user.pk).update(is_active=False)
    assert freshness.due_profiles() == []


def test_one_users_check_ignores_the_others(due_user: User) -> None:
    other = User.objects.create(username="gh_6", last_login=timezone.now())
    assert freshness.due_profiles(other) == []
    assert len(freshness.due_profiles(due_user)) == 1


def sign_in_as(client: Client, user: User) -> None:
    User.objects.filter(pk=user.pk).update(username=f"gh_{IDENTITY['id']}")
    GitHubAccount.objects.filter(user=user).update(github_id=IDENTITY["id"])
    mock_github_ok(respx.mock)
    response = callback(client, code=CODE, state=start(client))
    assert response["Location"].endswith(django_settings.FRONTEND_SIGNED_IN_PATH)


def generations() -> int:
    return SyncJob.objects.filter(job_type="recommendation_generation").count()


@respx.mock
def test_signing_in_after_a_long_time_starts_the_generation(client: Client, due_user: User) -> None:
    signed_in_ago(due_user, 90 * 86400)
    sign_in_as(client, due_user)
    assert generations() == 1


@respx.mock
def test_signing_in_with_current_recommendations_starts_nothing(
    client: Client, due_user: User
) -> None:
    with patch("services.ranking.freshness.due_profiles", return_value=[]):
        sign_in_as(client, due_user)
    assert generations() == 0


@respx.mock
def test_a_failing_check_never_fails_the_sign_in(
    client: Client, due_user: User, caplog: pytest.LogCaptureFixture
) -> None:
    with patch("services.accounts.start_due_generations", side_effect=RuntimeError("db")):
        sign_in_as(client, due_user)
    assert "after sign-in" in caplog.text


# --- Audit retention ----------------------------------------------------------------


def entry(action: str, days: int) -> AuditEvent:
    event = AuditEvent.objects.create(action=action, outcome="failure", ip_hash="abc")
    AuditEvent.objects.filter(pk=event.pk).update(created_at=timezone.now() - timedelta(days=days))
    return event


def test_retention_clears_addresses_and_deletes_failed_sign_ins() -> None:
    sign_in, old_failure = entry("sign_in", 91), entry("sign_in_failed", 91)
    recent, deletion = entry("sign_in_failed", 10), entry("account_deleted", 730)
    older_failure = entry("sign_in_failed", 89)

    apply_audit_retention()

    kept = dict(AuditEvent.objects.values_list("pk", "ip_hash"))
    assert kept == {sign_in.pk: "", recent.pk: "abc", deletion.pk: "", older_failure.pk: "abc"}
    assert old_failure.pk not in kept
    sign_in.refresh_from_db()
    assert (sign_in.action, sign_in.outcome) == ("sign_in", "failure")


def test_retention_is_scheduled_and_checked() -> None:
    tasks = {item["task"] for item in django_settings.CELERY_BEAT_SCHEDULE.values()}
    assert "accounts.apply_audit_retention" in tasks
    for name in ("AUDIT_ADDRESS_RETENTION_DAYS", "AUDIT_FAILED_SIGN_IN_RETENTION_DAYS"):
        with override_settings(**{name: 0}):
            assert ids(sync_github_config_check()) == ["core.E020"]


# --- Key rotation -------------------------------------------------------------------

OLD_KEY, NEW_KEY = Fernet.generate_key().decode(), Fernet.generate_key().decode()


def rotate() -> str:
    out = StringIO()
    call_command("rotate_token_encryption", stdout=out)
    return out.getvalue()


def account_under(key: str, token: str) -> GitHubAccount:
    with override_settings(TOKEN_ENCRYPTION_KEYS=[key]):
        refresh = encrypt_token(f"ghr_of_{token}")
        account = GitHubAccountFactory(token=token, refresh_token_encrypted=refresh)
    return cast(GitHubAccount, account)


def test_rotation_lets_the_old_key_go() -> None:
    accounts_ = [account_under(OLD_KEY, "gho_one"), account_under(OLD_KEY, "gho_two")]
    account_under(NEW_KEY, "gho_three")
    with override_settings(TOKEN_ENCRYPTION_KEYS=[NEW_KEY, OLD_KEY]):
        report = rotate()
        assert report.startswith("2 re-encrypted, 1 already used the newest key, 0 unreadable")
        assert rotate().startswith("0 re-encrypted, 3 already used the newest key, 0 unreadable")
    with override_settings(TOKEN_ENCRYPTION_KEYS=[NEW_KEY]):
        for account, token in zip(accounts_, ("gho_one", "gho_two"), strict=True):
            account.refresh_from_db()
            assert decrypt_token(account.access_token_encrypted) == token
            assert decrypt_token(account.refresh_token_encrypted) == f"ghr_of_{token}"
            assert token not in report and account.access_token_encrypted not in report


def test_rotation_leaves_an_unreadable_credential() -> None:
    lost = account_under(Fernet.generate_key().decode(), "gho_lost")
    account_under(OLD_KEY, "gho_one")
    with override_settings(TOKEN_ENCRYPTION_KEYS=[NEW_KEY, OLD_KEY]):
        assert rotate().startswith("1 re-encrypted, 0 already used the newest key, 1 unreadable")
    before = lost.access_token_encrypted
    lost.refresh_from_db()
    assert lost.access_token_encrypted == before


def test_rotation_never_overwrites_a_sign_in() -> None:
    account = account_under(OLD_KEY, "gho_one")
    with override_settings(TOKEN_ENCRYPTION_KEYS=[NEW_KEY, OLD_KEY]):
        signed_in = encrypt_token("gho_signed_in")

        def encrypt(token: str) -> str:
            GitHubAccount.objects.filter(pk=account.pk).update(access_token_encrypted=signed_in)
            return "stale"

        with patch("services.github.accounts.encrypt_token", side_effect=encrypt):
            rotate()
    account.refresh_from_db()
    assert account.access_token_encrypted == signed_in
