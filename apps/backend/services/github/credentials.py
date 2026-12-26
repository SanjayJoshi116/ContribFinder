"""The access token background work uses for a user, renewed when it expires (change
expiring-github-tokens, design D2 to D5).

Using a refresh token ends it and the old access token, so only one renewal may run: it claims
the account row, calls GitHub without a lock or transaction, and stores the new pair only while
the claim is still its own. A sign-in clears the claim, so the newer credential always wins.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from github.models import GitHubAccount
from services.crypto import TokenDecryptionError, decrypt_token

from . import oauth
from .accounts import credential_fields, queue_revocation
from .errors import GitHubAuthError, GitHubTransientError

# Renew this long before the expiry: a job must not start with a token about to end.
RENEW_BEFORE = timedelta(minutes=5)
POLL_SECONDS = 0.5


@dataclass(frozen=True)
class Credential:
    token: str
    cache_generation: int

    def __repr__(self) -> str:
        return "<Credential>"


def usable_credential(user_id: int, *, refused: str | None = None) -> Credential:
    """The user's current token, renewed first when it is about to expire or is the one GitHub
    ``refused``. Raises GitHubAuthError when the user must sign in again, and
    GitHubTransientError when another renewal does not finish in time."""
    deadline = time.monotonic() + _claim_lifetime().total_seconds()
    renewed = False
    while True:
        # The cache generation comes with it from the database: a ``User`` object may predate
        # a deletion (SVC-16).
        account = GitHubAccount.objects.select_related("user").filter(user_id=user_id).first()
        if account is None:
            raise GitHubAuthError("No connected GitHub account")
        token = _decrypted(account.access_token_encrypted)
        if token != refused and (renewed or not _ends_soon(account.token_expires_at)):
            return Credential(token, account.user.github_cache_generation)
        if not account.refresh_token_encrypted:
            if token == refused:
                raise GitHubAuthError("GitHub refused the stored token")
            return Credential(token, account.user.github_cache_generation)  # GitHub decides
        if (claim := _claim(account)) is not None:
            _renew(account, claim)
            renewed = True  # once is enough, however short the new token's life is
        elif time.monotonic() >= deadline:
            raise GitHubTransientError("Another renewal of the GitHub token did not finish")
        else:
            time.sleep(POLL_SECONDS)


def _claim_lifetime() -> timedelta:
    """Longer than a renewal request can take (the timeout applies to each of its phases)."""
    return timedelta(seconds=max(60.0, 4 * settings.GITHUB_HTTP_TIMEOUT))


def _ends_soon(expires_at: datetime | None) -> bool:
    return expires_at is not None and expires_at <= timezone.now() + RENEW_BEFORE


def _decrypted(encrypted: str) -> str:
    try:
        return decrypt_token(encrypted)
    except TokenDecryptionError:
        # A key rotation dropped the key: the user must sign in again (github_auth_invalid).
        raise GitHubAuthError("Stored GitHub token cannot be decrypted") from None


def _claim(account: GitHubAccount) -> uuid.UUID | None:
    """Claim the renewal of the credential just read, or None when it changed meanwhile or
    another renewal holds it. A claim left by a dead worker can be taken over."""
    claim, now = uuid.uuid4(), timezone.now()
    free = Q(refresh_claim=None) | Q(refresh_claimed_at__lt=now - _claim_lifetime())
    claimed = GitHubAccount.objects.filter(
        free, pk=account.pk, access_token_encrypted=account.access_token_encrypted
    ).update(refresh_claim=claim, refresh_claimed_at=now)
    return claim if claimed else None


def _renew(account: GitHubAccount, claim: uuid.UUID) -> None:
    """Renew the claimed credential and store it; the caller reads the row again."""
    held = GitHubAccount.objects.filter(pk=account.pk, refresh_claim=claim)
    try:
        ends = account.refresh_token_expires_at
        if ends is not None and ends <= timezone.now():
            raise GitHubAuthError("The GitHub refresh token has expired")
        renewed = oauth.refresh_access_token(_decrypted(account.refresh_token_encrypted))
    except Exception:
        held.update(refresh_claim=None, refresh_claimed_at=None)
        raise
    fields = credential_fields(renewed)
    if not held.update(**fields, updated_at=timezone.now()):
        # Disconnected or signed in again meanwhile: the new pair must not stay valid. The
        # revocation spares a grant that is in use.
        queue_revocation(
            fields["access_token_encrypted"],
            account.github_id,
            grant=True,
            refresh_encrypted=fields["refresh_token_encrypted"],
            expires_at=renewed.expires_at,
        )
