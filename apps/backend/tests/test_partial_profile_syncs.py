"""partial-profile-syncs: a sync that GitHub cuts short still builds the profile, and its status
says what is missing."""

from datetime import timedelta
from typing import Any
from unittest.mock import patch

import httpx
import pytest
import respx
from celery.exceptions import Retry
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from developers.models import DeveloperProfile
from github.tasks import sync_github_profile
from jobs.models import SyncJob
from repositories.models import Repository, RepositoryDependency
from services import jobs
from services.errors import JobCancelled
from services.github.client import GitHubClient
from services.github.errors import GitHubTransientError
from services.github.sync import OPTIONAL_STEPS, coverage, initial_steps

from .test_github_sync import API, SYNC, mock_github, repo_json, tree_url
from .test_github_sync_profile import calls, links, mock_contributions, mock_manifests

pytestmark = pytest.mark.django_db

STEP_URLS = {
    "languages": f"{API}/repos/octocat/r1/languages",
    "dependencies": tree_url("octocat/r1"),
    "contributions": f"{API}/search/issues",
}
LONG_WAIT = httpx.Response(429, headers={"Retry-After": "5000"})  # above the maximum wait
STATUS = "/api/v1/sync/status"


def mock_sync(repos: list[dict[str, Any]] | None = None) -> None:
    """A sync that succeeds, with exact language routes that a test can replace."""
    repos = repos or [repo_json(1)]
    for repo in repos:  # before mock_github's pattern: respx takes the first match
        respx.get(f"{API}/repos/{repo['full_name']}/languages").respond(200, json={"Python": 10})
    mock_github(respx.mock, repos=repos)
    mock_manifests(respx.mock, "octocat/r1", {"requirements.txt": "django\n"})
    mock_contributions(respx.mock, prs=["pallets/flask"])


def sync(user: User, **fields: Any) -> SyncJob:
    # An earlier sync read the manifests; without a push the next one would not ask again.
    Repository.objects.update(manifests_read_at=None)
    job = SyncJob.objects.create(
        user=user, job_type=SYNC, status="PENDING", steps=initial_steps(), **fields
    )
    sync_github_profile.apply(args=(job.pk,), throw=True)
    job.refresh_from_db()
    return job


# --- optional steps --------------------------------------------------------------------------


@pytest.mark.parametrize("step", OPTIONAL_STEPS)
@respx.mock
@override_settings(CELERY_TASK_ALWAYS_EAGER=False)  # with a worker, on the first attempt
def test_a_wait_above_the_maximum_skips_the_optional_steps(user: User, step: str) -> None:
    mock_sync()
    respx.get(STEP_URLS[step]).mock(return_value=LONG_WAIT)

    job = sync(user)

    left_out = OPTIONAL_STEPS[OPTIONAL_STEPS.index(step) :]
    assert (job.status, job.error_code) == ("COMPLETED", "")
    assert {name for name, state in job.steps.items() if state == "skipped"} == set(left_out)
    assert job.steps["analysis"] == "done"
    assert job.metadata["unfinished"] == dict.fromkeys(left_out, "github_rate_limited")
    assert str(respx.calls.last.request.url).startswith(STEP_URLS[step])  # nothing asked after it
    assert DeveloperProfile.objects.filter(user=user).exists()


@respx.mock
@override_settings(CELERY_TASK_ALWAYS_EAGER=False, SYNC_MAX_ATTEMPTS=3)
def test_an_outage_is_retried_until_the_last_attempt(user: User) -> None:
    mock_sync()
    respx.get(STEP_URLS["dependencies"]).respond(503)
    job = SyncJob.objects.create(user=user, job_type=SYNC, status="PENDING", steps=initial_steps())
    for _ in range(2):
        with (
            patch.object(sync_github_profile, "retry", side_effect=Retry()),
            pytest.raises(Retry),
        ):
            sync_github_profile.apply(args=(job.pk,), throw=True)
        job.refresh_from_db()
        assert (job.status, job.steps["dependencies"]) == ("RETRYING", "failed")

    sync_github_profile.apply(args=(job.pk,), throw=True)

    job.refresh_from_db()
    assert job.status == "COMPLETED"
    assert job.metadata["unfinished"] == dict.fromkeys(
        ("dependencies", "contributions"), "github_unavailable"
    )
    assert calls("/search/issues") == 0


@respx.mock
def test_without_a_worker_the_first_attempt_is_the_last(user: User) -> None:
    mock_sync()
    respx.get(STEP_URLS["languages"]).respond(429, headers={"Retry-After": "60"})
    job = sync(user)
    assert (job.status, job.steps["languages"]) == ("COMPLETED", "skipped")
    assert calls("/repos/octocat/r1/languages") == 1


@respx.mock
def test_languages_read_before_the_failure_count(user: User) -> None:
    mock_sync([repo_json(1), repo_json(2)])  # r2 pushed later: read first
    respx.get(STEP_URLS["languages"]).mock(return_value=LONG_WAIT)
    sync(user)
    r1, r2 = (Repository.objects.get(full_name=f"octocat/r{n}") for n in (1, 2))
    assert (r1.languages.count(), r2.languages.count()) == (0, 1)
    assert DeveloperProfile.objects.get(user=user).skills.filter(skill__slug="python").exists()


@respx.mock
def test_earlier_data_is_kept(user: User) -> None:
    mock_sync()
    sync(user)
    respx.get(STEP_URLS["dependencies"]).mock(return_value=LONG_WAIT)
    sync(user)
    assert list(links(user)) == ["pallets/flask"]
    assert RepositoryDependency.objects.filter(name="django").exists()


@pytest.mark.parametrize(
    ("url", "answer", "code"),
    [
        (STEP_URLS["dependencies"], httpx.Response(401), "github_auth_invalid"),
        (f"{API}/user", LONG_WAIT, "github_rate_limited"),
        (f"{API}/users/octocat/repos", httpx.Response(503), "github_unavailable"),
    ],
)
@respx.mock
def test_other_failures_still_end_the_sync(
    user: User, url: str, answer: httpx.Response, code: str
) -> None:
    mock_sync()
    respx.get(url).mock(return_value=answer)
    job = sync(user)
    assert (job.status, job.error_code) == ("FAILED", code)
    assert not DeveloperProfile.objects.filter(user=user).exists()


@pytest.mark.parametrize(
    ("error", "outcome"),
    [
        (ValueError("bug"), ("FAILED", "internal_error")),
        (JobCancelled(), ("RUNNING", "")),  # left to whoever ended or took over the job
    ],
)
@respx.mock
def test_internal_errors_and_cancellation_are_not_skipped(
    user: User, error: Exception, outcome: tuple[str, str]
) -> None:
    mock_sync()
    with patch("services.github.sync.read_all_manifests", side_effect=error):
        job = sync(user)
    assert (job.status, job.error_code) == outcome
    assert job.metadata["unfinished"] == {}


@respx.mock
def test_unreadable_manifests_are_recorded(user: User) -> None:
    mock_sync()
    sync(user)
    respx.get(STEP_URLS["dependencies"]).respond(451)
    job = sync(user)
    repo = Repository.objects.get(full_name="octocat/r1")
    assert (job.status, job.steps["dependencies"]) == ("COMPLETED", "done")
    assert job.metadata["dependencies_skipped"] == [repo.pk]
    assert repo.dependencies.filter(name="django").exists()


@respx.mock
def test_every_request_may_fail(user: User, monkeypatch: pytest.MonkeyPatch) -> None:
    """Each request of a sync in turn fails for good: the job always ends, no step is left
    running, and what an earlier sync stored stays."""
    mock_sync([repo_json(1), repo_json(2)])
    send = GitHubClient._send
    asked = 0
    failing = 0

    def failing_send(self: GitHubClient, *args: Any) -> httpx.Response:
        nonlocal asked
        asked += 1
        if asked == failing:
            raise GitHubTransientError("GET /x returned 503")
        return send(self, *args)

    monkeypatch.setattr(GitHubClient, "_send", failing_send)
    assert sync(user).status == "COMPLETED"
    total = asked
    assert total >= 10

    outcomes = []
    for failing in range(1, total + 1):
        asked = 0
        job = sync(user)
        assert asked == failing  # nothing is asked after the failure
        assert not {"running", "pending"} & set(job.steps.values()) or job.status == "FAILED"
        assert "running" not in job.steps.values()
        outcomes.append(job.status)
        assert list(links(user)) == ["pallets/flask"]
        assert RepositoryDependency.objects.filter(name="django").exists()
        assert DeveloperProfile.objects.filter(user=user).exists()
    # Profile, README and the repository list are needed; the rest is optional.
    assert outcomes == ["FAILED"] * 3 + ["COMPLETED"] * (total - 3)


# --- cooldown --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("unfinished", "status"), [({"contributions": "github_unavailable"}, 202), ({}, 429)]
)
def test_no_cooldown_after_an_unfinished_sync(
    signed_in_client: APIClient, user: User, unfinished: dict[str, str], status: int
) -> None:
    SyncJob.objects.create(
        user=user,
        job_type=SYNC,
        status="COMPLETED",
        completed_at=timezone.now() - timedelta(minutes=1),
        metadata={"unfinished": unfinished},
    )
    with patch("github.tasks.sync_github_profile.delay"):
        assert signed_in_client.post("/api/v1/profile/sync").status_code == status


# --- summary ---------------------------------------------------------------------------------


@respx.mock
def test_summary_of_a_complete_sync(signed_in_client: APIClient, user: User) -> None:
    mock_sync()
    sync(user)
    body = signed_in_client.get(STATUS).json()
    assert set(body) == {"job", "analysis", "last_synced_at", "coverage"}
    assert body["coverage"] == {
        "repositories_total": 1,
        "repositories_read": 1,
        "repositories_unreadable": 0,
        "repositories_truncated": False,
        "manifests_total": 1,
        "manifests_read": 1,
        "contributed_total": 1,
        "contributed_read": 1,
        "contributions_incomplete": False,
        "unfinished_steps": [],
    }
    assert "metadata" not in body["job"]


@respx.mock
@override_settings(GITHUB_SYNC_MAX_REPOS=2, GITHUB_MAX_PAGES=1)
def test_summary_of_a_capped_cut_off_and_blocked_sync(user: User) -> None:
    repos = [repo_json(1), repo_json(2), repo_json(3)]
    mock_sync(repos)
    respx.get(f"{API}/users/octocat/repos").respond(
        200, json=repos, headers={"Link": f'<{API}/users/octocat/repos?page=2>; rel="next"'}
    )
    # Blocked for languages and for manifests: one repository.
    respx.get(f"{API}/repos/octocat/r3/languages").respond(451)
    respx.get(tree_url("octocat/r3")).respond(451)
    summary = coverage(sync(user))
    assert summary is not None
    assert (summary["repositories_total"], summary["repositories_read"]) == (3, 2)
    assert (summary["repositories_unreadable"], summary["repositories_truncated"]) == (1, True)
    assert (summary["manifests_total"], summary["manifests_read"]) == (2, 1)


@respx.mock
def test_summary_of_an_unfinished_sync(user: User) -> None:
    mock_sync()
    respx.get(STEP_URLS["languages"]).mock(return_value=LONG_WAIT)
    summary = coverage(sync(user))
    assert summary is not None
    assert summary["unfinished_steps"] == list(OPTIONAL_STEPS)
    assert summary["manifests_total"] is summary["contributed_read"] is None


@respx.mock
def test_summary_belongs_to_the_last_completed_sync(
    signed_in_client: APIClient, user: User
) -> None:
    mock_sync()
    sync(user)
    jobs.new_job(user, SYNC)
    body = signed_in_client.get(STATUS).json()
    assert body["job"]["status"] == "PENDING"
    assert body["coverage"]["repositories_read"] == 1


def test_no_summary_for_a_sync_from_before_it_existed(
    signed_in_client: APIClient, user: User
) -> None:
    SyncJob.objects.create(
        user=user,
        job_type=SYNC,
        status="COMPLETED",
        completed_at=timezone.now(),
        metadata={"repos_total": 3, "repo_ids": [1], "languages_skipped": []},
    )
    body = signed_in_client.get(STATUS).json()
    assert body["coverage"] is None
    assert body["last_synced_at"] is not None
