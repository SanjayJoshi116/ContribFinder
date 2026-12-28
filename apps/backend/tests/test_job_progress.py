"""step-progress-counts: how far the running step of a job is."""

from types import ModuleType
from typing import Any

import httpx
import pytest
import respx
from rest_framework.test import APIClient

from accounts.models import User
from jobs.models import SyncJob
from services import jobs
from services.discovery import service as discovery_service
from services.github import sync as sync_service
from services.job_progress import step_progress

from .shared_fixtures import developer, single_band  # noqa: F401
from .test_discovery_service import HTTPX, RICH, apis, mock_search  # noqa: F401
from .test_discovery_service import run as run_discovery
from .test_github_sync import repo_json
from .test_partial_profile_syncs import mock_sync, sync

pytestmark = [pytest.mark.django_db, pytest.mark.respx(assert_all_called=False)]


def seen_progress(
    monkeypatch: pytest.MonkeyPatch, module: ModuleType, client: APIClient, path: str
) -> list[tuple[str, int, int]]:
    """The (step, done, total) the status endpoint gives after each stored piece of progress."""
    seen: list[tuple[str, int, int]] = []
    original = module.merge_metadata

    def merge(job: SyncJob, values: dict[str, Any], **fields: Any) -> None:
        original(job, values, **fields)
        body = client.get(path).json()["job"]
        assert "metadata" not in body
        if progress := body["progress"]:
            step = next(name for name, state in body["steps"].items() if state == "running")
            seen.append((step, progress["done"], progress["total"]))

    monkeypatch.setattr(module, "merge_metadata", merge)
    return seen


@respx.mock
def test_a_sync_counts_its_repositories(
    signed_in_client: APIClient, user: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    mock_sync([repo_json(1), repo_json(2)])
    seen = seen_progress(monkeypatch, sync_service, signed_in_client, "/api/v1/sync/status")
    assert sync(user).status == "COMPLETED"
    assert seen == [
        ("languages", 1, 2),
        ("languages", 2, 2),
        ("dependencies", 0, 2),
        ("dependencies", 1, 2),
        ("dependencies", 2, 2),
        ("contributions", 0, 1),
        ("contributions", 1, 1),
    ]
    assert signed_in_client.get("/api/v1/sync/status").json()["job"]["progress"] is None


def test_a_discovery_counts_searches_and_projects(
    signed_in_client: APIClient,
    user: User,
    developer,
    respx_mock,
    apis,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        if request.url.params["q"].startswith("language:"):
            return httpx.Response(422, json={"message": "Validation Failed"})  # counts as done
        return httpx.Response(200, json={"items": [HTTPX, RICH]})

    mock_search(respx_mock, {}).mock(side_effect=respond)
    path = "/api/v1/discovery/status"
    seen = seen_progress(monkeypatch, discovery_service, signed_in_client, path)
    job = run_discovery(user)

    planned = len(job.metadata["plan"])
    assert job.metadata["queries_skipped"]
    searches = [(done, total) for step, done, total in seen if step == "search"]
    # First the start of the search is stored, then each search.
    assert searches == [(n, planned) for n in range(planned + 1)]
    assert [item[1:] for item in seen if item[0] == "analysis"][:3] == [(0, 2), (1, 2), (2, 2)]


@pytest.mark.parametrize(
    ("job_type", "status", "step", "metadata", "expected"),
    [
        (jobs.SYNC, "RUNNING", "languages", {"repo_ids": [1, 2], "languages_done": [1]}, (1, 2)),
        (jobs.SYNC, "RUNNING", "readme", {"repo_ids": [1, 2]}, None),
        (jobs.SYNC, "RUNNING", "contributions", {"repo_ids": [1, 2]}, None),  # no total yet
        (jobs.SYNC, "RUNNING", "languages", {"repo_ids": []}, None),
        (jobs.SYNC, "RUNNING", "languages", {"repo_ids": [1], "languages_done": [1, 2]}, (1, 1)),
        (jobs.SYNC, "RETRYING", "languages", {"repo_ids": [1, 2]}, None),
        (jobs.SYNC, "COMPLETED", "languages", {"repo_ids": [1, 2]}, None),
        (jobs.SYNC, "FAILED", "languages", {"repo_ids": [1, 2]}, None),
        # A resumed step goes on from what an earlier attempt stored.
        (
            jobs.DISCOVERY,
            "RUNNING",
            "analysis",
            {"analysis_plan": list(range(60)), "analyzed": list(range(25))},
            (25, 60),
        ),
        (jobs.KEYWORD_SEARCH, "RUNNING", "analysis", {"chosen": [1, 2]}, None),
    ],
)
def test_step_progress(
    job_type: str, status: str, step: str, metadata: dict[str, Any], expected: Any
) -> None:
    job = SyncJob(job_type=job_type, status=status, steps={step: "running"}, metadata=metadata)
    progress = step_progress(job)
    assert (progress and (progress["done"], progress["total"])) == expected
