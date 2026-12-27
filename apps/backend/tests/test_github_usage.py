"""github-usage-report: requests counted per job, and the report over them."""

import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from datetime import timedelta
from io import StringIO
from pathlib import Path
from typing import Any
from unittest.mock import patch

import httpx
import pytest
import respx
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import DatabaseError
from django.test import override_settings
from django.utils import timezone

from accounts.models import User
from jobs.models import SyncJob
from services.errors import JobCancelled
from services.github.client import PUBLIC_SCOPE, GitHubClient
from services.github.errors import GitHubError, GitHubRateLimited
from services.github.usage import GitHubUsage, recorded_usage
from services.github.usage_report import build

from .test_github_sync import API, mock_github, repo_json, run, running_sync_job

pytestmark = pytest.mark.django_db

LANGUAGES = f"{API}/repos/o/r/languages"
ZERO = {
    "requests": 0,
    "own_conditional": 0,
    "own_unchanged": 0,
    "shared_conditional": 0,
    "shared_unchanged": 0,
    "repeats": 0,
    "rate_limited": 0,
    "remaining": {},
}


def used(user: User, times: int = 1, scope: str | None = None) -> dict[str, Any]:
    usage = GitHubUsage()
    with GitHubClient.for_user(user, cache_scope=scope, usage=usage) as client:
        for _ in range(times):
            with suppress(GitHubError):
                client.get_languages("o/r")
    return usage.added_to({})


# --- counting --------------------------------------------------------------------------------


@pytest.mark.parametrize(("scope", "cache"), [(None, "own"), (PUBLIC_SCOPE, "shared")])
@respx.mock
def test_unchanged_answers_per_cache(user: User, scope: str | None, cache: str) -> None:
    respx.get(LANGUAGES).side_effect = [
        httpx.Response(200, json={"Go": 1}, headers={"ETag": '"e"'}),
        httpx.Response(304),
    ]
    assert used(user, 2, scope) == {
        **ZERO,
        "requests": 2,
        f"{cache}_conditional": 1,
        f"{cache}_unchanged": 1,
    }


@respx.mock
def test_redirects_and_repeats_are_requests(user: User) -> None:
    respx.get(LANGUAGES).respond(301, headers={"Location": f"{API}/repositories/9/languages"})
    respx.get(f"{API}/repositories/9/languages").side_effect = [
        httpx.Response(502),
        httpx.Response(200, json={"Go": 1}),
    ]
    assert used(user) == {**ZERO, "requests": 4, "repeats": 1}


@respx.mock
def test_rate_limits_and_the_lowest_quota(user: User) -> None:
    def quota(value: str, kind: str = "core") -> dict[str, str]:
        return {"X-RateLimit-Remaining": value, "X-RateLimit-Resource": kind}

    respx.get(LANGUAGES).side_effect = [
        httpx.Response(200, json={}, headers=quota("40")),
        httpx.Response(200, json={}, headers=quota("7", "search")),
        httpx.Response(200, json={}, headers=quota("many")),
        httpx.Response(200, json={}, headers={"X-RateLimit-Remaining": "1"}),
        httpx.Response(429, headers=quota("41")),
    ]
    assert used(user, 5) == {
        **ZERO,
        "requests": 5,
        "rate_limited": 1,
        "remaining": {"core": 40, "search": 7},
    }


def test_counting_from_threads() -> None:
    usage = GitHubUsage()
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda _: usage.count("requests"), range(2000)))
    assert usage.added_to({})["requests"] == 2000


# --- storing ---------------------------------------------------------------------------------


@respx.mock
def test_a_sync_records_its_requests_and_nothing_else(user: User) -> None:
    mock_github(respx.mock, repos=[repo_json(1)])
    job = running_sync_job(user)
    run(job)
    job.refresh_from_db()
    assert job.metadata["github_usage"] == {**ZERO, "requests": len(respx.calls)}


@respx.mock
@override_settings(CELERY_TASK_ALWAYS_EAGER=False)  # with a worker: a failed step is retried
def test_attempts_add_up_and_a_failed_one_counts(user: User) -> None:
    mock_github(respx.mock, repos=[repo_json(1)])
    respx.get(f"{API}/users/octocat/repos").side_effect = [
        httpx.Response(429, headers={"Retry-After": "60"}),
        httpx.Response(200, json=[repo_json(1)]),
    ]
    job = running_sync_job(user)
    with pytest.raises(GitHubRateLimited):
        run(job)
    job.refresh_from_db()
    assert (job.metadata["github_usage"]["requests"], len(respx.calls)) == (3, 3)
    run(job)
    job.refresh_from_db()
    assert job.metadata["github_usage"] == {
        **ZERO,
        "requests": len(respx.calls),
        "rate_limited": 1,
    }


def test_the_lowest_quota_of_all_attempts_is_kept(user: User) -> None:
    usage = GitHubUsage()
    usage.saw_quota({"X-RateLimit-Resource": "core", "X-RateLimit-Remaining": "30"})
    earlier = {**ZERO, "remaining": {"core": 20, "search": 5}}
    assert usage.added_to(earlier)["remaining"] == {"core": 20, "search": 5}


def test_a_cancelled_job_stores_nothing(user: User) -> None:
    job = running_sync_job(user)
    with pytest.raises(JobCancelled), recorded_usage(job):
        SyncJob.objects.filter(pk=job.pk).update(status="CANCELLED")
        raise JobCancelled()
    job.refresh_from_db()
    assert job.metadata == {}


def test_a_storing_failure_never_hides_the_jobs_error(user: User) -> None:
    job = running_sync_job(user)
    with (
        patch("services.github.usage.merge_metadata", side_effect=DatabaseError("gone")),
        pytest.raises(ValueError, match="the job's own"),
        recorded_usage(job),
    ):
        raise ValueError("the job's own")


# --- report ----------------------------------------------------------------------------------


def usage(requests: int, **fields: Any) -> dict[str, Any]:
    return {**ZERO, "requests": requests, **fields}


def test_figures() -> None:
    rows = [("github_profile_sync", usage(n)) for n in (300, 100, 200)]
    rows[0][1].update(own_conditional=80, own_unchanged=60, rate_limited=2, repeats=1)
    rows[0][1]["remaining"] = {"core": 900}
    rows[1][1]["remaining"] = {"core": 50, "search": 3}
    report = build([*rows, ("github_profile_sync", None)])
    assert report == {
        "github_profile_sync": {
            "jobs": 3,
            "jobs_without_usage": 1,
            "requests_median": 200,
            "requests_p90": 300,
            "requests_max": 300,
            "requests_total": 600,
            "own_unchanged_share": 0.75,
            "shared_unchanged_share": None,
            "repeats": 1,
            "rate_limited_requests": 2,
            "rate_limited_jobs": 1,
            "lowest_remaining": {"core": 50, "search": 3},
        }
    }


def test_percentile_and_one_job() -> None:
    many = build([("keyword_search", usage(n)) for n in range(1, 21)])["keyword_search"]
    assert (many["requests_median"], many["requests_p90"]) == (10.5, 18)
    one = build([("keyword_search", usage(7))])["keyword_search"]
    assert (one["requests_median"], one["requests_p90"], one["requests_max"]) == (7, 7, 7)


def finished(user: User, metadata: dict[str, Any], *, days_ago: int = 1, **fields: Any) -> None:
    values = {"job_type": "github_profile_sync", "status": "COMPLETED", **fields}
    when = timezone.now() - timedelta(days=days_ago)
    SyncJob.objects.create(user=user, started_at=when, metadata=metadata, **values)


def report(*args: str) -> str:
    out = StringIO()
    call_command("github_usage_report", *args, stdout=out)
    return out.getvalue()


def test_command_without_recorded_usage(user: User) -> None:
    assert "No recorded usage." in report()
    finished(user, {"repos_total": 3})
    output = report()
    assert "No recorded usage." in output
    assert "github_profile_sync: 0 jobs, 1 without recorded usage" in output


def test_command_covers_finished_jobs_in_the_window(user: User, tmp_path: Path) -> None:
    finished(user, {"github_usage": usage(120), "contrib_plan": ["secret/name"]})
    finished(user, {"github_usage": usage(500)}, days_ago=40, status="FAILED")
    finished(user, {"github_usage": usage(9000)}, status="RUNNING")
    assert "median 310" in report() and "maximum 500" in report()

    out = tmp_path / "usage.json"
    output = report("--since", "30", "--json", str(out))

    assert "maximum 120" in output
    stored = json.loads(out.read_text(encoding="utf-8"))
    assert stored["since_days"] == 30
    assert stored["job_types"]["github_profile_sync"]["requests_max"] == 120
    assert "secret" not in output + out.read_text(encoding="utf-8")
    assert user.username not in output


def test_command_refuses_a_window_below_a_day() -> None:
    with pytest.raises(CommandError, match="at least 1 day"):
        report("--since", "0")
