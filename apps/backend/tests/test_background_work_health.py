"""background-work-health: whether the scheduler and a worker are alive, as information only."""

from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from core import health
from jobs.tasks import recover_stale_jobs

from .test_job_recovery import make_job

pytestmark = pytest.mark.django_db

INTERVAL = timedelta(seconds=settings.JOB_RECOVERY_INTERVAL_SECONDS)


def answer(client: APIClient, redis: str = "ok") -> tuple[int, dict[str, Any]]:
    with patch("core.health.check_redis", return_value=redis):
        response = client.get("/api/v1/health/")
    return response.status_code, response.json()


def test_unknown_until_a_run_is_recorded(api_client: APIClient) -> None:
    assert answer(api_client)[1]["background_work"] == "unknown"
    recover_stale_jobs()
    assert answer(api_client)[1]["background_work"] == "ok"


@pytest.mark.parametrize(("intervals", "expected"), [(0.4, "ok"), (2.9, "ok"), (4, "late")])
def test_late_after_three_missed_runs_and_still_healthy(
    api_client: APIClient, intervals: float, expected: str
) -> None:
    with patch("core.health.timezone.now", return_value=timezone.now() - intervals * INTERVAL):
        health.record_background_run()
    code, body = answer(api_client)
    assert (code, body["status"], body["background_work"]) == (200, "ok", expected)
    assert set(body) == {"status", "checks", "background_work"}  # no times or numbers


def test_an_outage_of_redis_is_not_waited_for_twice(api_client: APIClient) -> None:
    health.record_background_run()
    with patch.object(cache, "get") as get:
        code, body = answer(api_client, redis="unavailable")
    get.assert_not_called()
    assert (code, body["status"], body["background_work"]) == (503, "degraded", "unknown")


def test_an_unreadable_record_is_unknown(api_client: APIClient) -> None:
    with patch.object(cache, "get", side_effect=ConnectionError("cache down")):
        code, body = answer(api_client)
    assert (code, body["background_work"]) == (200, "unknown")


def test_without_a_worker(api_client: APIClient) -> None:
    code, body = answer(api_client, redis="not_configured")
    assert (code, body["background_work"]) == (200, "not_configured")


def test_recovery_works_when_its_run_cannot_be_recorded(user, caplog) -> None:
    dead = make_job(user, "github_profile_sync", "RUNNING", age=timedelta(days=1))
    with (
        patch("github.tasks.sync_github_profile.delay"),
        patch.object(cache, "set", side_effect=ConnectionError("cache down")),
    ):
        assert recover_stale_jobs() == {"requeued": 1, "failed": 0}
    dead.refresh_from_db()
    assert dead.status == "RETRYING"
    assert "Background run not recorded (ConnectionError)" in caplog.text
