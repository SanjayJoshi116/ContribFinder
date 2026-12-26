import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from django.db import transaction
from django.utils import timezone

from accounts.models import AuditEvent, User
from github.models import GitHubAccount
from services import audit, dispatch
from services.crypto import TokenDecryptionError, decrypt_token, encrypt_token, uses_newest_key
from services.github.oauth import (
    GitHubIdentity,
    TokenResult,
    refresh_access_token,
    revoke_grant,
    revoke_token,
)

logger = logging.getLogger(__name__)


# Users created by a GitHub sign-in are named after their GitHub ID, never their login.
USERNAME_PREFIX = "gh_"


def signs_in_with_github(user: User) -> bool:
    return user.username.startswith(USERNAME_PREFIX)


class AccountInactive(Exception):
    """The GitHub user's account was deactivated: sign-in is refused, nothing is stored."""


def credential_fields(token: TokenResult) -> dict[str, Any]:
    """The ``GitHubAccount`` fields of a credential, encrypted. They replace every field of the
    previous one, a renewal in progress included."""
    return {
        "access_token_encrypted": encrypt_token(token.access_token),
        "token_expires_at": token.expires_at,
        "refresh_token_encrypted": encrypt_token(token.refresh_token)
        if token.refresh_token
        else "",
        "refresh_token_expires_at": token.refresh_expires_at,
        "refresh_claim": None,
        "refresh_claimed_at": None,
    }


@dataclass(frozen=True)
class LinkResult:
    user: User
    created_user: bool


@transaction.atomic
def link_github_account(identity: GitHubIdentity, token: TokenResult) -> LinkResult:
    """Create or update the user and GitHub account for a successful sign-in.

    The user is keyed by GitHub ID (``gh_<id>``), so a user who disconnected and signs in
    again is re-linked to their existing account rather than duplicated. A deactivated user
    raises ``AccountInactive`` before anything is written.
    """
    user, created_user = User.objects.select_for_update().get_or_create(
        username=f"{USERNAME_PREFIX}{identity.github_id}",
        defaults={"display_name": identity.name},
    )
    if not user.is_active:
        raise AccountInactive()
    if created_user:
        user.set_unusable_password()
        user.save(update_fields=["password"])
    elif identity.name and user.display_name != identity.name:
        user.display_name = identity.name
        user.save(update_fields=["display_name"])

    # Locked: a renewal storing its new pair in between would be overwritten unread.
    previous = (
        GitHubAccount.objects.select_for_update().filter(github_id=identity.github_id).first()
    )
    GitHubAccount.objects.update_or_create(
        github_id=identity.github_id,
        defaults={
            "user": user,
            "username": identity.login,
            "avatar_url": identity.avatar_url,
            "scopes": token.scopes,
            **credential_fields(token),
        },
    )
    if previous and _plaintext(previous.access_token_encrypted) not in (None, token.access_token):
        queue_account_revocation(previous, grant=False)
    return LinkResult(user=user, created_user=created_user)


def queue_account_revocation(account: GitHubAccount, *, grant: bool) -> None:
    """``queue_revocation`` of the credential ``account`` was read with."""
    queue_revocation(
        account.access_token_encrypted,
        account.github_id,
        grant=grant,
        refresh_encrypted=account.refresh_token_encrypted,
        expires_at=account.token_expires_at,
    )


def queue_revocation(
    encrypted: str,
    github_id: int | None,
    *,
    grant: bool,
    refresh_encrypted: str = "",
    expires_at: datetime | None = None,
) -> None:
    """Revoke a token off the request path, once the caller's transaction commits. Only
    ciphertext is queued. An expiring token takes its refresh token along: GitHub may not
    revoke with an expired one. A broker refusal is logged, never raised into the caller
    (``services.dispatch``)."""
    from github.tasks import revoke_later  # avoid import cycle

    args: list[str | int | bool | None] = [encrypted, github_id, grant]
    if refresh_encrypted and expires_at is not None:
        args += [refresh_encrypted, expires_at.isoformat()]
    dispatch.after_commit(revoke_later, *args, about="token revocation", robust=True)


def renewed_for_revocation(
    encrypted: str, github_id: int | None, refresh_encrypted: str, expires_at: str | None
) -> tuple[str, str, str | None]:
    """The credential to revoke, renewed when it has expired: both tokens encrypted and the new
    expiry. A token still stored is left alone (``revoke`` spares it): renewing would end it.
    Raises for the task's retry policy."""
    unchanged = (encrypted, refresh_encrypted, expires_at)
    if not refresh_encrypted or not expires_at:
        return unchanged
    if datetime.fromisoformat(expires_at) > timezone.now():
        return unchanged
    token, refresh_token = _plaintext(encrypted), _plaintext(refresh_encrypted)
    if token is None or refresh_token is None:
        return unchanged  # ``revoke`` logs the removed key
    current = _stored_token(github_id) if github_id is not None else None
    if current is not None and _plaintext(current) == token:
        return unchanged
    renewed = refresh_access_token(refresh_token)
    fields = credential_fields(renewed)
    return (
        fields["access_token_encrypted"],
        fields["refresh_token_encrypted"],
        renewed.expires_at.isoformat() if renewed.expires_at else None,
    )


def revoke(encrypted: str, github_id: int | None, *, grant: bool) -> None:
    """Revoke the grant (``grant``) or this one token. With ``github_id``, the account's current
    link decides: a token still stored is never revoked, and once the user has signed in again
    the grant is in use, so only this token goes. Raises for the task's retry policy."""
    token = _plaintext(encrypted)
    if token is None:
        logger.warning("GitHub revocation skipped: the token's encryption key was removed")
        return
    current = _stored_token(github_id) if github_id is not None else None
    if current is not None:
        if _plaintext(current) == token:
            return
        grant = False
    (revoke_grant if grant else revoke_token)(token)


def record_revocation_failure(code: str) -> None:
    """The final failure of a queued revocation, without the token or who it was for. Logged
    by the task (``log_failure``); this only audits it."""
    audit.record(
        AuditEvent.Action.GITHUB_REVOCATION_FAILED,
        AuditEvent.Outcome.FAILURE,
        metadata={"reason": code},
    )


def refuse_token(access_token: str, github_id: int | None = None, *, grant: bool) -> None:
    """Revoke in the background what a sign-in that did not complete was given: the whole grant
    (deactivated user) or only this token (a failure), which an existing connection survives.
    With ``github_id`` the token is spared if it was stored after all."""
    queue_revocation(encrypt_token(access_token), github_id, grant=grant)


def reencrypt_credentials() -> dict[str, int]:
    """Encrypt every stored credential with the newest key. Returns counts of accounts
    (``reencrypted``, ``current``, ``unreadable``). A row that changed since it was read was
    written with the newest key by a sign-in or renewal, and is left alone."""
    counts = {"reencrypted": 0, "current": 0, "unreadable": 0}
    fields = ("access_token_encrypted", "refresh_token_encrypted")
    for pk, *values in GitHubAccount.objects.order_by("pk").values_list("pk", *fields):
        read = dict(zip(fields, values, strict=True))
        stored = {name: value for name, value in read.items() if value}
        if all(uses_newest_key(value) for value in stored.values()):
            counts["current"] += 1
            continue
        plain = {name: _plaintext(value) for name, value in stored.items()}
        renewed = {name: encrypt_token(token) for name, token in plain.items() if token is not None}
        if len(renewed) < len(stored):
            counts["unreadable"] += 1
            continue
        changed = GitHubAccount.objects.filter(pk=pk, **read).update(**renewed)
        counts["reencrypted" if changed else "current"] += 1
    return counts


def _stored_token(github_id: int) -> str | None:
    return (
        GitHubAccount.objects.filter(github_id=github_id)
        .values_list("access_token_encrypted", flat=True)
        .first()
    )


def _plaintext(encrypted: str) -> str | None:
    """The token, or None when it was encrypted with a removed key."""
    try:
        return decrypt_token(encrypted)
    except TokenDecryptionError:
        return None
