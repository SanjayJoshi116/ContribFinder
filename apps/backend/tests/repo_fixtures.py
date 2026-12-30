"""Recorded GitHub responses for one candidate repository, and pool helpers (Phase 4)."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import respx
from django.utils import timezone

from repositories.models import Repository
from services.github.client import GitHubClient, GitHubRepo
from services.github.storage import upsert_repository
from services.repositories.analysis import Outcome, RepositoryAnalysisService
from services.repositories.staleness import PART_FIELDS, stale_parts

API = "https://api.github.com"


def repo_payload(full_name: str, github_id: int, **extra: Any) -> dict[str, Any]:
    owner, name = full_name.split("/")
    return {
        "id": github_id,
        "name": name,
        "full_name": full_name,
        "owner": {"login": owner},
        "html_url": f"https://github.com/{full_name}",
        "description": f"{name} project",
        "default_branch": "main",
        "stargazers_count": 500,
        "forks_count": 40,
        "open_issues_count": 12,
        "language": "Python",
        "fork": False,
        "archived": False,
        "private": False,
        "topics": ["python", "http"],
        "license": {"spdx_id": "MIT"},
        "pushed_at": (timezone.now() - timedelta(days=3)).isoformat(),
        **extra,
    }


def take_name(full_name: str = "org/tool", github_id: int = 2) -> Repository:
    """A discovery search stores ``github_id`` as ``full_name`` (releasing it from a holder)."""
    gh = GitHubRepo.from_api(repo_payload(full_name, github_id))
    return upsert_repository(gh, timezone.now(), metadata_fetched=False)


def same_repository(router: respx.MockRouter, full_name: str, github_id: int) -> respx.Route:
    """GitHub still serves ``github_id`` as ``full_name``: the identity check a refresh without
    metadata makes first (spec "Identity confirmed before a refresh without metadata")."""
    return router.get(f"{API}/repos/{full_name}").respond(
        200, json=repo_payload(full_name, github_id)
    )


def mock_repo_api(
    router: respx.MockRouter,
    full_name: str,
    github_id: int,
    *,
    readme: str | None = "# Project\nA library.",
    community: dict[str, Any] | None = None,
    labels: tuple[str, ...] = ("good first issue", "Help Wanted"),
    manifests: dict[str, str] | None = None,
    commits: int = 42,
    issues: list[dict[str, Any]] | None = None,
    root: tuple[str, ...] = (),
    workflows: tuple[str, ...] | None = None,
    templates: tuple[str, ...] | None = None,
    pulls: list[dict[str, Any]] | None = None,
    **payload: Any,
) -> dict[str, respx.Route]:
    """``root``: extra root entries besides the manifests (``name/`` is a directory).
    ``workflows``: the files of ``.github/workflows`` (None = no such directory, 404); its route
    exists only when ``root`` holds ``.github/``. ``templates``: the files of
    ``.github/ISSUE_TEMPLATE`` (None = 404), asked for only when ``community`` has no template."""
    base = f"{API}/repos/{full_name}"
    now = timezone.now()
    manifests = {"pyproject.toml": '[project]\ndependencies = ["httpx", "django"]\n'} | (
        manifests or {}
    )
    routes = {
        "metadata": router.get(base).respond(
            200, json=repo_payload(full_name, github_id, **payload)
        ),
        "languages": router.get(f"{base}/languages").respond(200, json={"Python": 9000}),
        "readme": router.get(f"{base}/readme").respond(
            *((200,) if readme is not None else (404,)),
            **({"text": readme} if readme is not None else {"json": {"message": "Not Found"}}),
        ),
        "community": router.get(f"{base}/community/profile").respond(
            200,
            json={
                "files": community
                if community is not None
                else {
                    "contributing": {"url": "c"},
                    "code_of_conduct_file": {"url": "coc"},
                    "issue_template": {"url": "i"},
                    "pull_request_template": None,
                }
            },
        ),
        "labels": router.get(f"{base}/labels").respond(
            200, json=[{"name": name} for name in labels]
        ),
        "contents": router.get(f"{base}/contents/").respond(
            200,
            json=[
                *(
                    {"name": name, "type": "file", "size": len(text)}
                    for name, text in manifests.items()
                ),
                *(
                    {"name": e.rstrip("/"), "type": "dir" if e.endswith("/") else "file", "size": 0}
                    for e in root
                ),
            ],
        ),
        "commits": router.get(f"{base}/commits").respond(
            200,
            json=[{"sha": "a"}],
            headers={
                "Link": f'<{API}/repositories/{github_id}/commits?page={commits}>; rel="last"'
            },
        ),
        "pulls": router.get(f"{base}/pulls").respond(
            200,
            json=pulls
            if pulls is not None
            else [
                {
                    "created_at": (now - timedelta(days=5)).isoformat(),
                    "merged_at": (now - timedelta(days=2)).isoformat(),
                    "updated_at": (now - timedelta(days=1)).isoformat(),
                }
            ],
        ),
        "contributors": router.get(f"{base}/contributors").respond(
            200,
            json=[{"login": "a"}],
            headers={"Link": f'<{API}/repositories/{github_id}/contributors?page=57>; rel="last"'},
        ),
        "release": router.get(f"{base}/releases/latest").respond(
            200, json={"published_at": (now - timedelta(days=20)).isoformat()}
        ),
        "issues": router.get(f"{base}/issues").respond(200, json=issues or []),
    }
    if community is not None and not community.get("issue_template"):
        routes["templates"] = router.get(f"{base}/contents/.github/ISSUE_TEMPLATE").respond(
            *((404,) if templates is None else (200,)),
            json=(
                {"message": "Not Found"}
                if templates is None
                else [{"name": n, "type": "file", "size": 100} for n in templates]
            ),
        )
    for name, text in manifests.items():
        routes[f"file:{name}"] = router.get(f"{base}/contents/{name}").respond(200, text=text)
    if ".github/" in root:
        routes["workflows"] = router.get(f"{base}/contents/.github/workflows").respond(
            *((404,) if workflows is None else (200,)),
            json=(
                {"message": "Not Found"}
                if workflows is None
                else [{"name": n, "type": "file", "size": 100} for n in workflows]
            ),
        )
    return routes


def issue_payload(number: int, **extra: Any) -> dict[str, Any]:
    """One item of ``GET /repos/{o}/{r}/issues``."""
    now = timezone.now()
    return {
        "id": 70_000 + number,
        "number": number,
        "title": f"Issue {number}",
        "body": "Something to fix.",
        "labels": [],
        "state": "open",
        "locked": False,
        "assignees": [],
        "author_association": "NONE",
        "comments": 0,
        "html_url": f"https://github.com/o/r/issues/{number}",
        "created_at": (now - timedelta(days=10)).isoformat(),
        "updated_at": (now - timedelta(days=1)).isoformat(),
        **extra,
    }


def comment_payload(number: int, body: str, **extra: Any) -> dict[str, Any]:
    """One item of ``GET /repos/{o}/{r}/issues/comments``, on issue ``number``."""
    return {
        "body": body,
        "issue_url": f"https://api.github.com/repos/o/r/issues/{number}",
        "created_at": "2026-12-16T10:00:00Z",
        "author_association": "NONE",
        "user": {"login": "somebody", "type": "User"},
        **extra,
    }


def expire_parts(repo: Repository, parts: list[str]) -> None:
    """Make ``parts`` stale (those not stale already): an analysis asked for particular parts
    fetches only the ones that are stale."""
    current = Repository.objects.get(pk=repo.pk)
    stale = stale_parts(current, timezone.now())
    old = timezone.now() - timedelta(days=365)
    fields = {PART_FIELDS[part]: old for part in parts if part not in stale}
    if fields:
        Repository.objects.filter(pk=repo.pk).update(**fields)


def analyze(client: GitHubClient, repo: Repository, parts: list[str] | None = None) -> Outcome:
    """Analyze ``repo``; explicit ``parts`` are made stale first (only stale ones are fetched)."""
    if parts:
        expire_parts(repo, parts)
    return RepositoryAnalysisService(client).run(repo.pk, parts)
