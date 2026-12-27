import logging
from typing import Any

from celery import shared_task
from django.conf import settings

from jobs.models import SyncJob
from services import dispatch
from services.data_deletion import purge_user_github_cache
from services.errors import log_failure
from services.github.accounts import record_revocation_failure, renewed_for_revocation, revoke
from services.github.errors import GitHubRateLimited
from services.github.oauth import OAuthError
from services.github.retry import Retry, attempt_number, decide_retry
from services.github.sync import GitHubSyncService
from services.jobs import (
    analyze_waiting_choice,
    claim_job,
    run_tracked_job,
    start_discovery_after,
)

__all__ = [
    "claim_job",
    "purge_user_cache",
    "revoke_later",
    "revoke_replaced_token",
    "sync_github_profile",
]

logger = logging.getLogger(__name__)


def _run(job: SyncJob) -> None:
    GitHubSyncService(job).run()


@shared_task(bind=True, name="github.sync_github_profile", acks_late=True, max_retries=None)
def sync_github_profile(self: Any, job_id: int) -> None:
    """Run a GitHub profile sync job. Takes only the job ID; never a credential. A completed
    sync starts repository discovery (Phase 4)."""
    run_tracked_job(
        self,
        job_id,
        _run,
        on_completed=start_discovery_after,
        on_failed=analyze_waiting_choice,
    )


# First try plus retries of a queued revocation.
REVOCATION_ATTEMPTS = 4


@shared_task(bind=True, name="github.revoke_later", acks_late=True, max_retries=None)
def revoke_later(
    self: Any,
    encrypted: str,
    github_id: int | None,
    grant: bool,
    refresh_encrypted: str = "",
    expires_at: str | None = None,
) -> None:
    """Revoke a GitHub grant or token (disconnect, account deletion, a replaced or refused
    token). Takes the tokens encrypted only: useless without the server's keys. An expired
    token is renewed first; a refresh token works once, so a retry carries the new pair. Temporary
    failures are retried by the shared policy; a final failure is audited without the token.
    Without a worker (eager mode) the first try is the last, as for tracked jobs: no inline
    retries inside the request."""
    try:
        encrypted, refresh_encrypted, expires_at = renewed_for_revocation(
            encrypted, github_id, refresh_encrypted, expires_at
        )
        revoke(encrypted, github_id, grant=grant)
    except Exception as exc:
        if isinstance(exc, GitHubRateLimited):
            # A revocation must not end for a long wait (the shared policy fails a wait above
            # the cap): try again after at most the cap, until the attempts run out.
            exc = GitHubRateLimited(str(exc), min(exc.retry_after, settings.GITHUB_MAX_RETRY_DELAY))
        decision = decide_retry(
            exc,
            attempt_number(
                self.request.retries + 1,
                REVOCATION_ATTEMPTS,
                eager=settings.CELERY_TASK_ALWAYS_EAGER,
            ),
            max_attempts=REVOCATION_ATTEMPTS,
            max_delay=settings.GITHUB_MAX_RETRY_DELAY,
        )
        if isinstance(decision, Retry):
            args = (encrypted, github_id, grant, refresh_encrypted, expires_at)
            raise self.retry(args=args, countdown=decision.countdown) from None
        # A bug keeps its traceback; GitHub refusing (OAuthError) does not. The task holds
        # ciphertext only, and ``revoke`` raises nothing that carries the plaintext.
        log_failure(logger, decision.code, exc, "GitHub revocation failed", expected=(OAuthError,))
        record_revocation_failure(decision.code)


# Tries of a purge that failed at a data deletion's commit (that first purge not counted).
PURGE_ATTEMPTS = 3


@shared_task(bind=True, name="github.purge_user_cache", acks_late=True, max_retries=None)
def purge_user_cache(self: Any, user_id: int) -> None:
    """Purge the user's GitHub response cache again after the purge at a data deletion's
    commit failed (``data_deletion._purge``). Retried while the cache stays down; after the
    last try the entries expire within ``GITHUB_ETAG_TTL``. Without a worker (eager mode)
    the first try is the last."""
    if purge_user_github_cache(user_id):
        return
    attempt = attempt_number(
        self.request.retries + 1, PURGE_ATTEMPTS, eager=settings.CELERY_TASK_ALWAYS_EAGER
    )
    if attempt < PURGE_ATTEMPTS:
        raise self.retry(countdown=settings.GITHUB_CACHE_BACKOFF_SECONDS)
    logger.warning("GitHub cache purge gave up after %s tries", PURGE_ATTEMPTS)


@shared_task(name="github.revoke_replaced_token", acks_late=True)
def revoke_replaced_token(github_id: int, previous_encrypted: str) -> None:
    """Messages queued before 0.12.41; new ones use ``revoke_later``."""
    dispatch.send(revoke_later, previous_encrypted, github_id, False, about="token revocation")
