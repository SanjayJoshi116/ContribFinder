"""nested-manifests: a sync also reads dependency files in folders below the root."""

from datetime import timedelta
from typing import Any

import httpx
import pytest
import respx
from django.test import override_settings
from django.utils import timezone

from accounts.models import User
from core.checks import sync_github_config_check
from developers.models import SkillEvidence
from e2e.builders import make_candidate_repo
from jobs.models import SyncJob
from repositories.models import Repository, RepositoryDependency
from services.github.client import RepositoryFile
from services.github.errors import GitHubRateLimited
from services.github.storage import replace_dependencies
from services.profiling.manifests import choose_manifests

from .checks_helpers import ids
from .test_github_client import client  # noqa: F401  (fixture)
from .test_github_sync import (
    API,
    mock_github,
    repo_json,
    run,
    running_sync_job,
    tree_json,
    tree_url,
)
from .test_github_sync_profile import calls, mock_manifests

R1 = "octocat/r1"
ROOT = f"{API}/repos/{R1}/contents/"


def choose(*paths: str, size: int = 10, max_files: int = 8) -> list[str]:
    return choose_manifests(
        [(path, size) for path in paths],
        max_files=max_files,
        max_bytes=100,
        excluded_dirs=["node_modules", "tests", "Examples"],
    )


# --- choice ----------------------------------------------------------------------------------


def test_closest_to_the_root_first_up_to_the_limit() -> None:
    nested = [f"services/s{n:02}/go.mod" for n in range(20)]
    chosen = choose("a/b/c/pom.xml", *reversed(nested), "z/package.json", "pyproject.toml")
    assert chosen == ["pyproject.toml", "z/package.json", *nested[:6]]
    assert choose("b/go.mod", "a/go.mod", max_files=1) == ["a/go.mod"]


@pytest.mark.parametrize(
    "path",
    [
        "node_modules/left-pad/package.json",
        "apps/web/node_modules/x/package.json",
        "Tests/project/pyproject.toml",
        "examples/celery/pyproject.toml",
        ".github/scripts/package.json",
        "apps/.cache/package.json",
        "apps/backend/README.md",
        "apps/package.json/index.js",
        "d" * 250 + "/go.mod",
    ],
)
def test_left_out(path: str) -> None:
    assert choose(path) == []


def test_edges_of_the_choice() -> None:
    assert choose("mytests/go.mod") == ["mytests/go.mod"]  # whole folder names only
    longest = "d" * 248 + "/go.mod"
    assert len(longest) == 255 and choose(longest) == [longest]
    assert choose("go.mod", size=100) == ["go.mod"]
    assert choose("go.mod", size=101) == []


@pytest.mark.parametrize("value", ["docs", ["docs", ""], ["a/b"], [1]])
def test_excluded_folders_are_checked(value: object) -> None:
    with override_settings(GITHUB_MANIFEST_EXCLUDED_DIRS=value):
        assert ids(sync_github_config_check()) == ["core.E053"]


# --- client ----------------------------------------------------------------------------------


@respx.mock
def test_only_regular_files_are_listed(client) -> None:
    entries = [
        {"path": "apps", "mode": "040000", "type": "tree"},
        {"path": "apps/go.mod", "mode": "100644", "type": "blob", "size": 5},
        {"path": "run.sh", "mode": "100755", "type": "blob", "size": 6},
        {"path": "link.toml", "mode": "120000", "type": "blob", "size": 7},
        {"path": "vendored", "mode": "160000", "type": "commit"},
    ]
    route = respx.get(tree_url("o/r")).respond(200, json={"tree": entries, "truncated": False})
    assert client.list_files("o/r") == [
        RepositoryFile("apps/go.mod", 5),
        RepositoryFile("run.sh", 6),
    ]
    assert route.calls.last.request.url.params["recursive"] == "1"


# --- sync ------------------------------------------------------------------------------------


def dependencies() -> set[tuple[str, str]]:
    return set(RepositoryDependency.objects.values_list("name", "manifest_path"))


def root_only(name: str, text: str) -> None:
    respx.get(ROOT).respond(200, json=[{"name": name, "type": "file", "size": len(text)}])
    respx.get(f"{ROOT}{name}").respond(200, text=text)


@pytest.mark.django_db
@respx.mock
def test_monorepo_gives_skills_with_their_path(user: User) -> None:
    mock_github(respx.mock, repos=[repo_json(1)], readme=None)
    mock_manifests(
        respx.mock,
        R1,
        {
            "apps/backend/pyproject.toml": '[project]\ndependencies = ["django"]\n',
            "apps/frontend/package.json": '{"dependencies": {"react": "19"}}',
        },
    )
    run(running_sync_job(user))
    assert dependencies() == {
        ("django", "apps/backend/pyproject.toml"),
        ("react", "apps/frontend/package.json"),
    }
    assert calls(f"/repos/{R1}/contents/") == 0
    details = SkillEvidence.objects.filter(source="dependency").values_list("detail", flat=True)
    assert "apps/backend/pyproject.toml: django" in details


@pytest.mark.django_db
@respx.mock
def test_the_shallowest_path_wins(user: User) -> None:
    mock_github(respx.mock, repos=[repo_json(1)])
    files = {"a/requirements.txt": "django\n", "requirements.txt": "django\n"}
    mock_manifests(respx.mock, R1, files)
    run(running_sync_job(user))
    assert dependencies() == {("django", "requirements.txt")}


@pytest.mark.parametrize(
    "listing",
    [
        httpx.Response(200, json=tree_json({"apps/go.mod": 5}, truncated=True)),
        httpx.Response(404),
        httpx.Response(200, text="[" + " " * 5000 + "]"),
    ],
    ids=["truncated", "missing", "too-large"],
)
@pytest.mark.django_db
@override_settings(GITHUB_MAX_RESPONSE_BYTES=4000)
@respx.mock
def test_falls_back_to_the_root(user: User, listing: httpx.Response) -> None:
    mock_github(respx.mock, repos=[repo_json(1)])
    respx.get(tree_url(R1)).mock(return_value=listing)
    root_only("requirements.txt", "django\n")
    job = running_sync_job(user)
    run(job)
    assert dependencies() == {("django", "requirements.txt")}
    assert job.metadata["dependencies_skipped"] == []


@pytest.mark.parametrize(
    ("change", "reads"),
    [
        ({}, 1),
        ({"pushed_at": "2999-01-01T00:00:00Z"}, 2),
        ({"manifests_read_at": timezone.now() - timedelta(days=8)}, 2),
        ({"manifests_read_at": None}, 2),  # a candidate analysis read the root only
    ],
    ids=["unchanged", "pushed", "old", "root-only"],
)
@pytest.mark.django_db
@respx.mock
def test_unchanged_repositories_are_not_read_again(
    user: User, change: dict[str, Any], reads: int
) -> None:
    pushed = change.pop("pushed_at", "2026-09-01T10:00:00Z")
    mock_github(respx.mock, repos=[repo_json(1)])
    mock_manifests(respx.mock, R1, {"a/requirements.txt": "django\n"})
    first = running_sync_job(user)
    run(first)
    SyncJob.objects.filter(pk=first.pk).update(status="COMPLETED")
    if change:
        Repository.objects.update(**change)
    respx.get(f"{API}/users/octocat/repos").respond(200, json=[repo_json(1, pushed=pushed)])
    second = running_sync_job(user)
    run(second)
    assert calls(f"/repos/{R1}/git/trees/HEAD") == reads
    assert dependencies() == {("django", "a/requirements.txt")}
    assert second.metadata["dependencies_done"] == first.metadata["dependencies_done"]


@pytest.mark.django_db
def test_a_root_only_read_is_not_a_full_one() -> None:
    repo = make_candidate_repo(1, manifests_read_at=timezone.now())
    replace_dependencies(repo, {("pypi", "django"): "requirements.txt"})
    repo.refresh_from_db()
    assert repo.manifests_read_at is None


@pytest.mark.django_db
@respx.mock
def test_empty_repository_has_no_dependencies(user: User) -> None:
    mock_github(respx.mock, repos=[repo_json(1)])
    respx.get(tree_url(R1)).respond(409, json={"message": "Git Repository is empty."})
    job = running_sync_job(user)
    run(job)
    assert (dependencies(), job.steps["dependencies"]) == (set(), "done")
    assert job.metadata["dependencies_skipped"] == []
    assert calls(f"/repos/{R1}/contents/") == 0


@pytest.mark.django_db
@respx.mock
def test_a_file_removed_after_the_listing_is_skipped(user: User) -> None:
    mock_github(respx.mock, repos=[repo_json(1)])
    mock_manifests(respx.mock, R1, {"a/go.mod": "x", "b/requirements.txt": "django\n"})
    respx.get(f"{ROOT}a/go.mod").respond(404)
    run(running_sync_job(user))
    assert dependencies() == {("django", "b/requirements.txt")}


@pytest.mark.django_db
@override_settings(CELERY_TASK_ALWAYS_EAGER=False)  # with a worker: a failed step is retried
@respx.mock
def test_a_rate_limit_is_not_a_missing_listing(user: User) -> None:
    mock_github(respx.mock, repos=[repo_json(1)])
    respx.get(tree_url(R1)).respond(429, headers={"Retry-After": "60"})
    with pytest.raises(GitHubRateLimited):
        run(running_sync_job(user))
    assert calls(f"/repos/{R1}/contents/") == 0
