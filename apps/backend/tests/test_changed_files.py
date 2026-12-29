"""pull-request-language-evidence: a sync stores which kinds of file pull requests changed."""

from typing import Any
from unittest.mock import patch

import httpx
import pytest
import respx
from django.test import override_settings

from accounts.models import User
from repositories.models import Repository, UserRepository
from services.github.client import GitHubClient
from services.github.sync import GitHubSyncService

from .test_github_client_profile import pr_item
from .test_github_sync import API, mock_github, repo_json, run, run_sync, running_sync_job
from .test_github_sync_profile import calls, links, mock_contributions

pytestmark = pytest.mark.django_db

TOOL = "org/tool"


def files_url(number: int, name: str = TOOL) -> str:
    return f"{API}/repos/{name}/pulls/{number}/files"


def mock_pulls(*pulls: tuple[str, int], incomplete: bool = False) -> None:
    """GitHub's search finds these (repository, number); each changed one Go file."""
    mock_github(respx.mock, repos=[repo_json(1)])
    mock_contributions(respx.mock, prs=[name for name, _ in pulls])
    items = [{**pr_item(name), "number": number} for name, number in pulls]
    respx.get(f"{API}/search/issues").respond(
        200, json={"items": items, "incomplete_results": incomplete}
    )
    for name, number in pulls:
        respx.get(files_url(number, name)).respond(200, json=[{"filename": "cmd/main.go"}])


def stored(user: User, name: str = TOOL) -> dict[str, Any]:
    link = UserRepository.objects.get(user=user, relation="contributor", repository__full_name=name)
    files: dict[str, Any] = link.merged_pr_files
    return files


def asked(number: int) -> int:
    return calls(f"/repos/{TOOL}/pulls/{number}/files")


@respx.mock
def test_only_kinds_of_file_are_stored(user: User) -> None:
    mock_pulls((TOOL, 5))
    names = ["src/secret_plan.py", "Dockerfile", "docs/other.PY", "LICENSE"]
    respx.get(files_url(5)).respond(200, json=[{"filename": n} for n in names])
    job = run_sync(user)
    assert stored(user) == {"5": ["dockerfile", "py"]}
    assert "secret" not in str(job.metadata)


@respx.mock
def test_files_are_read_once(user: User) -> None:
    mock_pulls((TOOL, 1), (TOOL, 2))
    run_sync(user)
    mock_pulls((TOOL, 3), (TOOL, 1), (TOOL, 2))
    run_sync(user)
    assert [asked(n) for n in (1, 2, 3)] == [1, 1, 1]
    assert stored(user) == {"1": ["go"], "2": ["go"], "3": ["go"]}


@respx.mock
@override_settings(GITHUB_CONTRIB_MAX_FILE_READS=2)
def test_later_syncs_read_what_is_over_the_limit(user: User) -> None:
    mock_pulls((TOOL, 9), (TOOL, 8), (TOOL, 7))
    assert run_sync(user).steps["contributions"] == "done"
    assert set(stored(user)) == {"9", "8"}  # in the search's order: newest first
    run_sync(user)
    assert set(stored(user)) == {"9", "8", "7"}


@respx.mock
def test_an_incomplete_list_is_not_asked_for_again(user: User) -> None:
    mock_pulls((TOOL, 5))
    respx.get(files_url(5)).respond(
        200,
        json=[{"filename": "README.md"}],
        headers={"Link": f'<{files_url(5)}?page=2>; rel="next"'},
    )
    run_sync(user)
    assert stored(user) == {"5": None}
    before = asked(5)
    run_sync(user)
    assert asked(5) == before


@respx.mock
def test_an_unreadable_pull_request_is_asked_for_again(user: User) -> None:
    mock_pulls((TOOL, 5), (TOOL, 6))
    respx.get(files_url(5)).respond(404)
    assert run_sync(user).steps["contributions"] == "done"
    assert stored(user) == {"6": ["go"]}
    run_sync(user)
    assert (asked(5), asked(6)) == (2, 1)


@respx.mock
def test_a_rate_limit_keeps_the_links_and_what_was_read(user: User) -> None:
    mock_pulls((TOOL, 5), (TOOL, 6))
    respx.get(files_url(6)).respond(429, headers={"Retry-After": "5000"})  # above the maximum
    job = run_sync(user)
    assert job.steps["contributions"] == "skipped"
    assert job.metadata["unfinished"] == {"contributions": "github_rate_limited"}
    assert job.steps["analysis"] == "done"
    assert links(user) == {TOOL: (2, 0)}
    assert stored(user) == {"5": ["go"]}


@respx.mock
@override_settings(CELERY_TASK_ALWAYS_EAGER=False, GITHUB_CONTRIB_MAX_FILE_READS=2)
def test_a_retry_continues_the_count(user: User) -> None:
    mock_pulls((TOOL, 5), (TOOL, 6), (TOOL, 7))
    go = httpx.Response(200, json=[{"filename": "main.go"}])
    # The client repeats a 503 once by itself.
    respx.get(files_url(6)).mock(side_effect=[httpx.Response(503), httpx.Response(503), go])
    job = running_sync_job(user)
    with pytest.raises(Exception, match="503"):
        run(job)
    assert stored(user) == {"5": ["go"]}
    run(job)
    assert stored(user) == {"5": ["go"], "6": ["go"]}
    assert (asked(5), asked(7)) == (1, 0)


@respx.mock
def test_a_complete_search_removes_what_it_no_longer_finds(user: User) -> None:
    mock_pulls((TOOL, 1), (TOOL, 2))
    run_sync(user)
    mock_pulls((TOOL, 2), incomplete=True)  # timed out: 1 may still be there
    run_sync(user)
    assert set(stored(user)) == {"1", "2"}
    mock_pulls((TOOL, 2))
    run_sync(user)
    assert set(stored(user)) == {"2"}


@respx.mock
def test_a_link_kept_for_its_pushes_loses_the_files(user: User) -> None:
    mock_pulls((TOOL, 1))
    run_sync(user)
    UserRepository.objects.filter(user=user, relation="contributor").update(push_count=1)
    mock_pulls()
    run_sync(user)
    assert links(user) == {TOOL: (0, 1)}
    assert stored(user) == {}


@respx.mock
def test_two_names_of_one_repository_join_their_numbers(user: User) -> None:
    mock_pulls(("old-org/tool", 1), (TOOL, 2))
    moved = repo_json(50, owner="org", full_name=TOOL, pushed="2026-08-01T10:00:00Z")
    for name in ("old-org/tool", TOOL):
        respx.get(f"{API}/repos/{name}").respond(200, json=moved)
    respx.get(files_url(1)).respond(200, json=[{"filename": "main.go"}])
    run_sync(user)
    assert links(user) == {TOOL: (2, 0)}
    assert set(stored(user)) == {"1", "2"}


@respx.mock
def test_a_plan_stored_by_an_older_version_keeps_the_files(user: User) -> None:
    mock_pulls((TOOL, 1))
    run_sync(user)
    job = running_sync_job(user)
    job.metadata = {
        "contrib_plan": [{"full_name": TOOL, "prs": 1, "pushes": 0, "last": None}],
        "contrib_done": {},
        "contrib_repos_total": 1,
        "contrib_capped": False,
        "contrib_prs_truncated": False,
        "contrib_prs_incomplete": False,
    }
    job.save()
    GitHubSyncService(job).run()
    assert stored(user) == {"1": ["go"]}


@respx.mock
def test_a_fork_costs_no_requests(user: User) -> None:
    mock_pulls((TOOL, 1))
    run_sync(user)
    Repository.objects.filter(full_name=TOOL).update(is_fork=True)
    link = UserRepository.objects.filter(user=user, relation="contributor")
    link.update(merged_pr_files={})
    service = GitHubSyncService(running_sync_job(user))
    with GitHubClient("token", cache_scope="user-1") as client:
        service._read_changed_files(client, link, {link.get().repository_id: {"numbers": [2]}})
    assert asked(2) == 0


@respx.mock
@pytest.mark.parametrize("status", [403, 451])
def test_a_blocked_project_costs_one_read(user: User, status: int) -> None:
    mock_pulls((TOOL, 5), (TOOL, 6), ("org/other", 7))
    respx.get(files_url(5)).respond(status)
    assert run_sync(user).metadata["contrib_files_read"] == 2
    assert (asked(5), asked(6)) == (1, 0)
    assert stored(user) == {}
    assert stored(user, "org/other") == {"7": ["go"]}


@respx.mock
def test_file_names_never_enter_the_cache() -> None:
    respx.get(files_url(5)).respond(
        200, json=[{"filename": "src/secret_plan.py"}], headers={"ETag": '"a"'}
    )
    with (
        GitHubClient("token", cache_scope="user-1") as client,
        patch("services.github.client.cache") as cache,
    ):
        assert client.list_pull_request_files(TOOL, 5) == (["src/secret_plan.py"], False)
    assert cache.mock_calls == []
