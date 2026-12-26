"""What a sign-in starts, and leaving: deleting GitHub data, disconnecting GitHub and deleting the
account (specs: data-controls "Delete GitHub-derived data", github-authentication "Disconnect
GitHub", data-controls "Delete account"), staff deactivating or reactivating a user
(github-authentication "Deactivating a user"), and signing out other devices. The views add only
the session handling.

GitHub is never called here: revocation is queued with the token encrypted, after the
transaction commits (invariant 3); a broker failure never stops the disconnect or deletion.
"""

from __future__ import annotations

import logging

from django.db import transaction
from django.http import HttpRequest

from accounts.models import AuditEvent, User
from github.models import GitHubAccount
from services import audit, data_deletion, jobs
from services.github.accounts import queue_account_revocation
from services.ranking.freshness import start_due_generations

logger = logging.getLogger(__name__)


def _lock_user(user: User) -> None:
    """Taken first by everything that ends a connection or deletes data, so it waits for a
    sign-in storing a credential (``link_github_account``) and all use one lock order. NO KEY:
    a running job may still insert rows that point at the user while it holds its own job."""
    User.objects.select_for_update(no_key=True).filter(pk=user.pk).values_list("pk").first()


def _unlink(user: User) -> str:
    """Delete the stored credential now and queue its revocation once committed. The caller
    holds the user's lock; the row is locked so a renewal cannot replace the pair just read."""
    account = GitHubAccount.objects.select_for_update().filter(user=user).first()
    if account is None:
        return "not_connected"
    account.delete()
    queue_account_revocation(account, grant=True)
    return "queued"


def _leave(user: User, request: HttpRequest, action: str) -> str:
    """What disconnecting and deleting share: unlink, delete the data, audit."""
    _lock_user(user)
    revocation = _unlink(user)
    deleted = data_deletion.delete_github_data(user)
    audit.record(
        action,
        AuditEvent.Outcome.SUCCESS,
        user=user,
        request=request,
        metadata={"revocation": revocation, "deleted": deleted},
    )
    return revocation


@transaction.atomic
def delete_github_data(user: User, request: HttpRequest) -> None:
    """Delete the user's GitHub-derived data and record it, all or nothing: a failing audit
    write leaves the data in place. The account and the GitHub connection stay."""
    _lock_user(user)
    deleted = data_deletion.delete_github_data(user)
    audit.record(
        AuditEvent.Action.GITHUB_DATA_DELETED,
        AuditEvent.Outcome.SUCCESS,
        user=user,
        request=request,
        metadata={"deleted": deleted},
    )


@transaction.atomic
def disconnect_github(user: User, request: HttpRequest) -> str:
    """Unlink GitHub and delete the user's GitHub data; returns the revocation state. A new
    unusable password changes the session auth hash, so every other session ends too."""
    revocation = _leave(user, request, AuditEvent.Action.GITHUB_DISCONNECT)
    user.set_unusable_password()
    user.save(update_fields=["password"])
    return revocation


@transaction.atomic
def delete_account(user: User, request: HttpRequest) -> None:
    """Unlink GitHub, delete the data, record, anonymize and delete the user, all or nothing:
    a failing delete leaves no "deleted" entry and the trail as it was. The entry is recorded
    while the user still exists and loses its user link with it (SET_NULL)."""
    _leave(user, request, AuditEvent.Action.ACCOUNT_DELETED)
    audit.anonymize_user_entries(user)
    user.delete()


class HasPassword(Exception):
    """The account signs in with a password, which ending its sessions would destroy."""


@transaction.atomic
def end_other_sessions(user: User, request: HttpRequest) -> None:
    """End every session of the user by changing the session auth hash; the caller renews the
    current one. Raises ``HasPassword`` for a staff account."""
    if user.has_usable_password():
        raise HasPassword()
    user.set_unusable_password()
    user.save(update_fields=["password"])
    audit.record(
        AuditEvent.Action.OTHER_SESSIONS_ENDED,
        AuditEvent.Outcome.SUCCESS,
        user=user,
        request=request,
    )


@transaction.atomic
def deactivate_user(user: User) -> None:
    """Stop the user's jobs, drop and revoke the GitHub credential and end every session. The
    data stays: this can be undone. Audited without an address, which would be the staff
    member's; Django's admin log records who did it."""
    _lock_user(user)
    jobs.cancel_active_syncs(user)
    revocation = _unlink(user)
    user.is_active = False
    user.set_unusable_password()  # changes the session auth hash
    user.save(update_fields=["is_active", "password"])
    audit.record(
        AuditEvent.Action.ACCOUNT_DEACTIVATED,
        AuditEvent.Outcome.SUCCESS,
        user=user,
        metadata={"revocation": revocation, "via": "admin"},
    )


@transaction.atomic
def reactivate_user(user: User) -> None:
    """Allow sign-in again; the next one stores a new credential."""
    user.is_active = True
    user.save(update_fields=["is_active"])
    audit.record(
        AuditEvent.Action.ACCOUNT_REACTIVATED,
        AuditEvent.Outcome.SUCCESS,
        user=user,
        metadata={"via": "admin"},
    )


def start_work_after_sign_in(user: User) -> None:
    """Queue the first GitHub sync or the one that refused access stopped, else the generation
    the periodic run left out while the user was away; sign-in must never fail or wait because
    of it."""
    try:
        if jobs.needs_sync_at_sign_in(user):
            jobs.start_profile_sync(user, enforce_cooldown=False)
        else:
            start_due_generations(user)
    except Exception:
        logger.exception("Could not queue background work after sign-in")
