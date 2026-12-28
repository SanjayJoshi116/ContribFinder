"""Retry policy for GitHub sync jobs (design D4). Pure: easy to test, no Celery."""

import random
from collections.abc import Callable
from dataclasses import dataclass

from django.conf import settings

from services.errors import INTERNAL_ERROR, PermanentJobError

from .errors import (
    GitHubAuthError,
    GitHubError,
    GitHubRateLimited,
    GitHubTransientError,
)

# GitHub refused the credential: for a user's job, signing in again fixes it.
AUTH_INVALID = "github_auth_invalid"

BACKOFF_BASE_SECONDS = 30
BACKOFF_MAX_SECONDS = 600


@dataclass(frozen=True)
class Retry:
    countdown: int
    code: str


@dataclass(frozen=True)
class Fail:
    code: str
    # Seconds until GitHub accepts requests again; only for a rate limit.
    retry_after: int | None = None


def attempt_number(executed: int, max_attempts: int, *, eager: bool) -> int:
    """The attempt to decide on. Without a worker (eager mode) the first try is the last: a
    retry would run inline, inside the request, with no backoff."""
    return max_attempts if eager else executed


def decide_retry(
    error: Exception,
    attempts: int,
    *,
    max_attempts: int,
    max_delay: int,
    rng: Callable[[], float] = random.random,
) -> Retry | Fail:
    """Decide what to do after ``error`` on execution number ``attempts`` (1-based)."""
    if isinstance(error, PermanentJobError):
        return Fail(error.code)
    if isinstance(error, GitHubAuthError):
        return Fail(AUTH_INVALID)
    if isinstance(error, GitHubRateLimited):
        if error.retry_after > max_delay or attempts >= max_attempts:
            return Fail("github_rate_limited", error.retry_after)
        return Retry(error.retry_after + 1 + int(rng() * 5), "github_rate_limited")
    if isinstance(error, GitHubTransientError):
        if attempts >= max_attempts:
            return Fail("github_unavailable")
        backoff = min(BACKOFF_BASE_SECONDS * 2 ** (attempts - 1), BACKOFF_MAX_SECONDS)
        return Retry(backoff + int(rng() * backoff * 0.2), "github_unavailable")
    if isinstance(error, GitHubError):
        return Fail("github_error")
    return Fail(INTERNAL_ERROR)


def decide_for_job(error: Exception, attempts: int) -> Retry | Fail:
    """``decide_retry`` with the configured limits of tracked jobs, for the job runner and for a
    step that must know whether its error would end the job."""
    return decide_retry(
        error,
        attempt_number(
            attempts, settings.SYNC_MAX_ATTEMPTS, eager=settings.CELERY_TASK_ALWAYS_EAGER
        ),
        max_attempts=settings.SYNC_MAX_ATTEMPTS,
        max_delay=settings.GITHUB_MAX_RETRY_DELAY,
    )
