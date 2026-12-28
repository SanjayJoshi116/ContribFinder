"""job-waiting-state: why a job waits, until when, and that no worker took it."""

from datetime import timedelta
from unittest.mock import patch

import pytest
from celery.exceptions import Retry
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from github.tasks import sync_github_profile
from jobs.models import SyncJob
from repositories.tasks import generate_candidates
from services import jobs
from services.github.errors import GitHubRateLimited, GitHubTransientError

pytestmark = pytest.mark.django_db

STATUS = "/api/v1/sync/status"
MINUTE = timedelta(minutes=1)


def seconds_left(job: SyncJob) -> float:
    assert job.retry_at is not None
    return (job.retry_at - timezone.now()).total_seconds()


def stored(user: User, job_type: str = jobs.SYNC, **fields: object) -> SyncJob:
    """A new job whose stored fields are replaced, automatic times included."""
    job = jobs.new_job(user, job_type)
    SyncJob.objects.filter(pk=job.pk).update(**fields)
    job.refresh_from_db()
    return job


# --- time and reason -------------------------------------------------------------------------


@override_settings(CELERY_TASK_ALWAYS_EAGER=False)  # with a worker; eager mode never retries
def test_a_short_rate_limit_gives_its_reason_and_time(user: User) -> None:
    job = jobs.new_job(user, jobs.SYNC)
    with (
        patch("github.tasks._run", side_effect=GitHubRateLimited("GET /user returned 429", 300)),
        patch.object(sync_github_profile, "retry", side_effect=Retry()) as retry,
        pytest.raises(Retry),
    ):
        sync_github_profile.apply(args=(job.pk,), throw=True)
    job.refresh_from_db()
    assert (job.status, job.error_code) == ("RETRYING", "github_rate_limited")
    assert 290 < seconds_left(job) <= 306
    assert seconds_left(job) == pytest.approx(retry.call_args.kwargs["countdown"], abs=5)

    claimed = jobs.claim_job(job.pk)
    assert claimed is not None
    assert (claimed.status, claimed.error_code, claimed.retry_at) == ("RUNNING", "", None)


@override_settings(CELERY_TASK_ALWAYS_EAGER=False)
def test_an_outage_gives_the_end_of_the_backoff(user: User) -> None:
    job = jobs.new_job(user, jobs.DISCOVERY)
    with (
        patch("repositories.tasks._discover", side_effect=GitHubTransientError("503")),
        patch.object(generate_candidates, "retry", side_effect=Retry()),
        pytest.raises(Retry),
    ):
        generate_candidates.apply(args=(job.pk,), throw=True)
    job.refresh_from_db()
    assert (job.status, job.error_code) == ("RETRYING", "github_unavailable")
    assert 25 < seconds_left(job) <= 36


def test_a_long_rate_limit_fails_with_its_end(signed_in_client: APIClient, user: User) -> None:
    job = jobs.new_job(user, jobs.SYNC)
    with patch("github.tasks._run", side_effect=GitHubRateLimited("429", 2400)):
        sync_github_profile.delay(job.pk)
    job.refresh_from_db()
    assert (job.status, job.error_code) == ("FAILED", "github_rate_limited")
    assert 2390 < seconds_left(job) <= 2400
    assert signed_in_client.get(STATUS).json()["job"]["retry_at"] is not None


def test_other_failures_have_no_time(user: User) -> None:
    job = jobs.new_job(user, jobs.SYNC)
    with patch("github.tasks._run", side_effect=ValueError("bug")):
        sync_github_profile.delay(job.pk)
    job.refresh_from_db()
    assert (job.status, job.retry_at) == ("FAILED", None)


@override_settings(SYNC_STALE_AFTER_SECONDS=600)
def test_a_job_requeued_after_its_worker_died_has_no_reason(user: User) -> None:
    job = stored(user, status="RETRYING", error_code="github_unavailable", retry_at=timezone.now())
    assert jobs.claim_job(job.pk) is not None
    SyncJob.objects.filter(pk=job.pk).update(updated_at=timezone.now() - timedelta(minutes=20))
    with patch("github.tasks.sync_github_profile.delay"):
        assert jobs.recover_stale_jobs() == {"requeued": 1, "failed": 0}
    job.refresh_from_db()
    assert (job.status, job.error_code, job.retry_at) == ("RETRYING", "", None)


def test_a_job_cancelled_while_waiting_keeps_neither(user: User) -> None:
    job = stored(
        user,
        status="RETRYING",
        error_code="github_rate_limited",
        retry_at=timezone.now() + 5 * MINUTE,
    )
    assert jobs.cancel_active_syncs(user) == 1
    job.refresh_from_db()
    assert (job.status, job.error_code, job.retry_at) == ("CANCELLED", "", None)


# --- not picked up ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("status", "created", "updated", "retry", "waiting"),
    [
        ("PENDING", -2 * MINUTE, timedelta(0), None, True),  # recovery just sent it again
        ("PENDING", -MINUTE / 6, -MINUTE / 6, None, False),
        ("RETRYING", -9 * MINUTE, -2 * MINUTE, 5 * MINUTE, False),
        ("RETRYING", -9 * MINUTE, -7 * MINUTE, -2 * MINUTE, True),
        ("RETRYING", -9 * MINUTE, -2 * MINUTE, None, True),
        ("RETRYING", -9 * MINUTE, timedelta(0), None, False),
        ("RUNNING", -9 * MINUTE, -2 * MINUTE, None, False),
        ("COMPLETED", -9 * MINUTE, -2 * MINUTE, None, False),
        ("FAILED", -9 * MINUTE, -2 * MINUTE, -2 * MINUTE, False),
        ("CANCELLED", -9 * MINUTE, -2 * MINUTE, None, False),
    ],
)
def test_waiting(
    signed_in_client: APIClient,
    user: User,
    status: str,
    created: timedelta,
    updated: timedelta,
    retry: timedelta | None,
    waiting: bool,
) -> None:
    now = timezone.now()
    job = stored(
        user,
        status=status,
        created_at=now + created,
        updated_at=now + updated,
        retry_at=None if retry is None else now + retry,
    )
    assert signed_in_client.get(STATUS).json()["job"]["waiting"] is waiting
    updated_at = job.updated_at
    job.refresh_from_db()
    assert (job.status, job.updated_at) == (status, updated_at)  # reading changes nothing


def test_a_start_returns_the_waiting_job(signed_in_client: APIClient, user: User) -> None:
    job = stored(user, created_at=timezone.now() - 5 * MINUTE)
    body = signed_in_client.post("/api/v1/profile/sync").json()
    assert (body["id"], body["waiting"]) == (job.pk, True)
    assert SyncJob.objects.filter(user=user).count() == 1
