"""lasting-contributions: contributor links outlive GitHub's 30 days of public events."""

from datetime import timedelta
from typing import Any, cast

import httpx
import pytest
import respx
from django.test import override_settings
from django.utils import timezone

from accounts.models import User
from e2e.builders import make_candidate_repo
from jobs.models import SyncJob
from repositories.models import Repository, UserRepository
from services.github.errors import GitHubTransientError
from services.github.sync import coverage, cut_short

from .factories import UserFactory
from .test_github_client_profile import pr_item
from .test_github_sync import API, mock_github, repo_json, run, running_sync_job
from .test_github_sync_profile import calls, links, mock_contributions

pytestmark = pytest.mark.django_db

CONTRIBUTOR = UserRepository.Relation.CONTRIBUTOR


def linked(user: User, github_id: int, name: str, *, prs: int = 0, pushes: int = 0) -> Repository:
    """A contribution an earlier sync stored; its repository was read ``github_id`` days ago."""
    repo = make_candidate_repo(
        github_id, name, synced_at=timezone.now() - timedelta(days=github_id)
    )
    UserRepository.objects.create(
        user=user,
        repository=repo,
        relation=CONTRIBUTOR,
        merged_pr_count=prs,
        push_count=pushes,
        last_contributed_at=timezone.now() - timedelta(days=40),
    )
    return repo


def answer(github_id: int, name: str, **fields: Any) -> respx.Route:
    """GitHub's answer for a repository looked up by its ID."""
    owner = name.split("/")[0]
    payload = {**repo_json(1, owner=owner, full_name=name), "id": github_id, **fields}
    respx.get(f"{API}/repos/{name}/languages").respond(200, json={"Go": 100})
    return respx.get(f"{API}/repositories/{github_id}").respond(200, json=payload)


def sync(user: User, prs: list[str] | None = None, pushes: tuple[str, ...] = ()) -> SyncJob:
    mock_github(respx.mock, repos=[repo_json(1)])
    mock_contributions(respx.mock, prs=prs or [], pushes=pushes)
    job = running_sync_job(user)
    run(job)
    SyncJob.objects.filter(pk=job.pk).update(status="COMPLETED")
    job.refresh_from_db()
    return job


@respx.mock
def test_a_push_stays_after_github_stops_listing_it(user: User) -> None:
    repo = linked(user, 7, "org/tool", pushes=2)
    before = UserRepository.objects.get(repository=repo).last_contributed_at
    answer(7, "org/tool")
    sync(user)
    assert links(user) == {"org/tool": (0, 2)}
    assert UserRepository.objects.get(repository=repo).last_contributed_at == before


@respx.mock
def test_pull_requests_gone_from_a_complete_search(user: User) -> None:
    linked(user, 7, "org/prs", prs=3)
    linked(user, 8, "org/both", prs=3, pushes=1)
    answer(8, "org/both")
    sync(user)
    assert links(user) == {"org/both": (0, 1)}
    assert calls("/repositories/7") == 0


@respx.mock
@override_settings(GITHUB_CONTRIB_MAX_PRS=1)
def test_pull_requests_outside_a_cut_off_search_stay(user: User) -> None:
    linked(user, 7, "org/prs", prs=3)
    linked(user, 150, "a/seen", prs=5)
    answer(7, "org/prs")
    sync(user, prs=["a/seen", "a/seen"])  # one of them is over the limit
    assert links(user) == {"org/prs": (3, 0), "a/seen": (5, 0)}


@respx.mock
def test_pull_requests_missing_from_a_search_that_timed_out_stay(user: User) -> None:
    linked(user, 7, "org/prs", prs=3)
    linked(user, 150, "a/seen", prs=5)
    answer(7, "org/prs")
    mock_github(respx.mock, repos=[repo_json(1)])
    mock_contributions(respx.mock, prs=["a/seen"])
    respx.get(f"{API}/search/issues").respond(
        200, json={"incomplete_results": True, "items": [pr_item("a/seen")]}
    )
    job = running_sync_job(user)
    run(job)
    job.refresh_from_db()
    assert links(user) == {"org/prs": (3, 0), "a/seen": (5, 0)}
    summary = coverage(job)
    assert summary is not None and summary["contributions_incomplete"] is True
    assert cut_short(job)  # no cooldown: a refresh can add what is missing


@respx.mock
@override_settings(GITHUB_CONTRIB_MAX_REPOS=1)
def test_pull_requests_outside_a_capped_plan_stay(user: User) -> None:
    linked(user, 7, "org/prs", prs=1)
    answer(7, "org/prs")
    sync(user, prs=["a/more", "a/more", "org/prs"])
    assert links(user) == {"org/prs": (1, 0), "a/more": (2, 0)}


@respx.mock
def test_overlapping_pushes_are_not_added_up(user: User) -> None:
    sync(user, pushes=("org/tool",) * 3)
    sync(user, pushes=("org/tool",) * 4)
    assert links(user) == {"org/tool": (0, 4)}
    sync(user, pushes=("org/tool",))
    assert links(user) == {"org/tool": (0, 4)}


@respx.mock
def test_a_complete_search_corrects_the_pull_requests(user: User) -> None:
    sync(user, prs=["org/tool"] * 3)
    sync(user, prs=["org/tool"])
    assert links(user) == {"org/tool": (1, 0)}


@respx.mock
def test_a_kept_repository_read_recently_is_not_asked_for(user: User) -> None:
    repo = linked(user, 7, "org/tool", pushes=2)
    Repository.objects.filter(pk=repo.pk).update(synced_at=timezone.now() - timedelta(hours=1))
    sync(user)
    assert calls("/repositories/7") == 0
    assert links(user) == {"org/tool": (0, 2)}


@pytest.mark.parametrize("status", [403, 451])
@respx.mock
def test_a_blocked_kept_repository_stays(user: User, status: int) -> None:
    linked(user, 7, "org/tool", pushes=2)
    respx.get(f"{API}/repositories/7").respond(status, json={"message": "blocked"})
    sync(user)
    assert links(user) == {"org/tool": (0, 2)}


@respx.mock
def test_a_kept_repository_that_is_gone_or_private_goes(user: User) -> None:
    repo = linked(user, 7, "org/tool", pushes=2)
    respx.get(f"{API}/repositories/7").respond(404)
    sync(user)
    assert links(user) == {}
    assert Repository.objects.filter(pk=repo.pk).exists()


@respx.mock
def test_a_kept_repository_transferred_to_the_user_goes(user: User) -> None:
    linked(user, 7, "org/tool", pushes=2)
    answer(7, "octocat/tool")
    sync(user)
    assert links(user) == {}


@respx.mock
def test_a_kept_repository_is_followed_to_its_new_name(user: User) -> None:
    linked(user, 7, "org/tool", pushes=2)
    answer(7, "new-org/tool")
    sync(user)
    assert links(user) == {"new-org/tool": (0, 2)}


@respx.mock
@override_settings(GITHUB_CONTRIB_MAX_REPOS=2)
def test_the_longest_unread_are_checked_first(user: User) -> None:
    for n in (7, 8, 9):
        linked(user, n, f"org/r{n}", pushes=1)
        answer(n, f"org/r{n}")
    sync(user)
    assert [calls(f"/repositories/{n}") for n in (7, 8, 9)] == [0, 1, 1]
    sync(user)
    assert calls("/repositories/7") == 1
    assert len(links(user)) == 3


@respx.mock
@override_settings(CELERY_TASK_ALWAYS_EAGER=False)  # with a worker: a failed step is retried
def test_a_retry_does_not_repeat_the_checks(user: User) -> None:
    for n in (7, 8, 9):
        linked(user, n, f"org/r{n}", pushes=1)
    respx.get(f"{API}/repositories/9").respond(404)  # checked first
    answer(7, "org/r7")
    payload = {**repo_json(1, owner="org", full_name="org/r8"), "id": 8}
    respx.get(f"{API}/repos/org/r8/languages").respond(200, json={"Go": 1})
    respx.get(f"{API}/repositories/8").side_effect = [
        httpx.Response(503),
        httpx.Response(503),
        httpx.Response(200, json=payload),
    ]
    mock_github(respx.mock, repos=[repo_json(1)])
    job = running_sync_job(user)
    with pytest.raises(GitHubTransientError):
        run(job)
    assert len(links(user)) == 3  # nothing removed before the step is complete
    run(job)
    assert [calls(f"/repositories/{n}") for n in (7, 8, 9)] == [1, 3, 1]
    assert set(links(user)) == {"org/r7", "org/r8"}


@respx.mock
def test_another_users_link_is_untouched(user: User) -> None:
    repo = linked(user, 7, "org/tool", pushes=2)
    other = cast(User, UserFactory())
    UserRepository.objects.create(
        user=other, repository=repo, relation=CONTRIBUTOR, merged_pr_count=1, push_count=1
    )
    respx.get(f"{API}/repositories/7").respond(404)
    sync(user)
    assert links(user) == {}
    assert links(other) == {"org/tool": (1, 1)}


@respx.mock
def test_a_contribution_seen_again_counts_from_the_stored_link(user: User) -> None:
    linked(user, 150, "org/tool", pushes=5)
    sync(user, prs=["org/tool"])
    assert links(user) == {"org/tool": (1, 5)}
