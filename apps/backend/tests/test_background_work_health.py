"""Whether the scheduler, a worker and every periodic task are alive, as information only
(changes background-work-health, health-by-database-only)."""

from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.tasks import apply_audit_retention
from core import health
from github.tasks import purge_user_cache
from jobs.tasks import recover_stale_jobs

from .test_job_recovery import make_job

pytestmark = pytest.mark.django_db

INTERVAL = timedelta(seconds=settings.JOB_RECOVERY_INTERVAL_SECONDS)
RETENTION = "accounts.apply_audit_retention"  # once a day
DAY = timedelta(days=1)


def answer(client: APIClient, redis: str = "ok") -> tuple[int, dict[str, Any]]:
    with patch("core.health.check_redis", return_value=redis):
        response = client.get("/api/v1/health/")
    return response.status_code, response.json()


def record(task: str, ago: timedelta = timedelta()) -> None:
    with patch("core.health.timezone.now", return_value=timezone.now() - ago):
        health.record_background_run(task)


def last_run(task: str) -> Any:
    return cache.get(health._key(task))


def test_unknown_until_the_job_recovery_ran(api_client: APIClient) -> None:
    apply_audit_retention.apply()
    assert last_run(RETENTION) is not None
    assert answer(api_client)[1]["background_work"] == "unknown"
    recover_stale_jobs.apply()
    assert answer(api_client)[1]["background_work"] == "ok"


@pytest.mark.parametrize(("intervals", "expected"), [(0.4, "ok"), (2.9, "ok"), (4, "late")])
def test_late_after_three_missed_runs_and_still_healthy(
    api_client: APIClient, intervals: float, expected: str
) -> None:
    record(health.JOB_RECOVERY, intervals * INTERVAL)
    code, body = answer(api_client)
    assert (code, body["status"], body["background_work"]) == (200, "ok", expected)
    assert set(body) == {"status", "checks", "background_work"}  # no times, names or numbers


def test_one_task_that_keeps_failing_is_late_and_named_in_the_log(
    api_client: APIClient, caplog: pytest.LogCaptureFixture
) -> None:
    record(RETENTION, 4 * DAY)
    recover_stale_jobs.apply()
    assert f"Periodic tasks without a recent success: {RETENTION}" in caplog.text
    caplog.clear()
    _, body = answer(api_client)
    assert (body["status"], body["background_work"]) == ("ok", "late")
    assert RETENTION not in str(body)
    assert RETENTION not in caplog.text  # anyone can ask for the answer, at any rate


def test_a_task_that_never_succeeded_turns_late(api_client: APIClient) -> None:
    record(health.JOB_RECOVERY, 4 * DAY)  # the first one after the deployment
    recover_stale_jobs.apply()
    assert answer(api_client)[1]["background_work"] == "late"


def test_the_first_day_is_ok(api_client: APIClient, caplog: pytest.LogCaptureFixture) -> None:
    record(health.JOB_RECOVERY, timedelta(hours=1))
    for task in ("repositories.process_repository_backlog", health.JOB_RECOVERY):
        record(task)
    assert answer(api_client)[1]["background_work"] == "ok"
    assert "without a recent success" not in caplog.text


def test_the_recovery_never_replaces_a_record(api_client: APIClient) -> None:
    record(RETENTION, 2 * DAY)
    before = last_run(RETENTION)
    recover_stale_jobs.apply()
    assert last_run(RETENTION) == before


def test_an_emptied_cache_starts_counting_again(api_client: APIClient) -> None:
    record(RETENTION, 4 * DAY)
    cache.clear()
    assert answer(api_client)[1]["background_work"] == "unknown"
    recover_stale_jobs.apply()
    assert answer(api_client)[1]["background_work"] == "ok"


def test_a_failed_run_is_not_recorded() -> None:
    with (
        patch("services.audit.apply_retention", side_effect=RuntimeError("no")),
        pytest.raises(RuntimeError),
    ):
        apply_audit_retention.apply()
    assert last_run(RETENTION) is None


def test_a_task_that_is_not_periodic_is_not_recorded() -> None:
    with patch.object(cache, "set") as store:
        health.record_background_run(purge_user_cache.name)
    store.assert_not_called()


def test_every_periodic_task_has_a_number_of_seconds_as_its_interval() -> None:
    assert health.JOB_RECOVERY in health._intervals()
    for task, seconds in health._intervals().items():
        assert isinstance(seconds, int | float) and seconds > 0, task


def test_the_answer_reads_the_cache_once(api_client: APIClient) -> None:
    with patch.object(cache, "get_many", return_value={}) as get_many:
        answer(api_client)
    get_many.assert_called_once()


def test_an_outage_of_redis_is_not_waited_for_twice(api_client: APIClient) -> None:
    record(health.JOB_RECOVERY)
    with patch.object(cache, "get_many") as get_many:
        code, body = answer(api_client, redis="unavailable")
    get_many.assert_not_called()
    assert (code, body["status"], body["background_work"]) == (200, "degraded", "unknown")


def test_an_unreadable_record_is_unknown(api_client: APIClient) -> None:
    with patch.object(cache, "get_many", side_effect=ConnectionError("cache down")):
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
        assert recover_stale_jobs.apply().result == {"requeued": 1, "failed": 0}
    dead.refresh_from_db()
    assert dead.status == "RETRYING"
    assert "Background run not recorded (ConnectionError)" in caplog.text
