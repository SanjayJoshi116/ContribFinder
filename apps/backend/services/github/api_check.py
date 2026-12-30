"""Whether GitHub's real answers still hold every value the client relies on.

Many fields are read with a default, so one that GitHub stops sending would pass quietly. This asks
for public data that is known to be there and reports what comes back empty.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from .client import GitHubClient
from .errors import (
    API_VERSION,
    GitHubAuthError,
    GitHubError,
    GitHubRateLimited,
    GitHubTransientError,
)

# Long-lived public repositories; replace one that no longer has a checked value.
FLASK = "pallets/flask"
FLASK_PULL = 5917  # merged; its files never change
HELLO = "octocat/Hello-World"  # always has open issues
AUTHOR = "dependabot[bot]"  # always has merged pull requests and events
LONG_AGO = datetime(2012, 1, 1, tzinfo=UTC)

# These say that the check could not run, not that an answer changed.
COULD_NOT_CHECK = (GitHubTransientError, GitHubRateLimited, GitHubAuthError)


def differences(client: GitHubClient) -> tuple[list[str], list[str]]:
    """``(problems, notices)``. Raises one of ``COULD_NOT_CHECK``."""
    problems: list[str] = []
    notices: list[str] = []
    try:
        supported = client.list_api_versions()
    except COULD_NOT_CHECK:
        raise
    except GitHubError as exc:
        problems.append(f"API version {API_VERSION}: {exc}")
    else:
        names = ", ".join(supported) or "none"
        if API_VERSION not in supported:
            problems.append(f"API version {API_VERSION} is not supported; GitHub lists: {names}")
        elif max(supported) > API_VERSION:
            notices.append(f"A newer API version than {API_VERSION} exists: {max(supported)}")

    for about, read in CHECKS:
        try:
            values = read(client)
        except COULD_NOT_CHECK:
            raise
        except GitHubError as exc:
            problems.append(f"{about}: {exc}")
        else:
            problems += [f"{about}: no {name}" for name, value in values.items() if not value]
    return problems, notices


def _repository(c: GitHubClient) -> dict[str, Any]:
    repo = c.get_repository(FLASK)
    names = (
        "description",
        "default_branch",
        "stars",
        "forks",
        "primary_language",
        "license_spdx",
        "created_at",
        "updated_at",
        "pushed_at",
        "topics",
    )
    return {name: getattr(repo, name) for name in names}


def _files(c: GitHubClient) -> dict[str, Any]:
    root = {entry.name: entry for entry in c.list_root_contents(FLASK)}
    files = c.list_files(FLASK) or []
    manifest = root.get("pyproject.toml")
    return {
        "root listing": root,
        "file type": manifest and manifest.type == "file",
        "file size": manifest and manifest.size,
        "files below the root": [f for f in files if "/" in f.path and f.size],
        "file content": c.get_file(FLASK, "pyproject.toml"),
        "README": c.get_readme(FLASK),
    }


def _community(c: GitHubClient) -> dict[str, Any]:
    community = c.get_community_profile(FLASK)
    return {
        "contributing guide": community.has_contributing,
        "contributing guide address": community.contributing_url,
        "code of conduct": community.has_code_of_conduct,
        "pull request template": community.has_pull_request_template,
    }


def _activity(c: GitHubClient) -> dict[str, Any]:
    return {
        "commits": c.count_commits_since(FLASK, LONG_AGO),
        "contributors": c.count_contributors(FLASK),
        "pull requests": c.recent_pull_requests(FLASK, LONG_AGO).opened,
        "release date": c.get_latest_release_date(FLASK),
        "labels": c.list_label_names(FLASK),
    }


def _pull_request_files(c: GitHubClient) -> dict[str, Any]:
    return {"changed files": c.list_pull_request_files(FLASK, FLASK_PULL)[0]}


def _issues(c: GitHubClient) -> dict[str, Any]:
    issues = c.list_open_issues(HELLO).issues
    return {
        "open issues": issues,
        "issue titles": any(i.title for i in issues),
        "issue text": any(i.body for i in issues),
        "issue comment counts": any(i.comments for i in issues),
        "issue links": all(i.html_url for i in issues),
        "issue author associations": all(i.opened_by_project is not None for i in issues),
        "issue dates": all(i.created_at and i.updated_at for i in issues),
    }


def _comments(c: GitHubClient) -> dict[str, Any]:
    # Whether somebody offers something changes by the day: only that the answer can be read.
    c.list_issue_offers(HELLO)
    return {}


def _contributions(c: GitHubClient) -> dict[str, Any]:
    merged, _cut_off, _incomplete = c.search_merged_pull_requests(AUTHOR)
    return {
        "merged pull requests": merged,
        "merge dates": any(pr.merged_at for pr in merged),
        "pull request numbers": all(pr.number for pr in merged),
        # Which events exist changes by the minute: only their shape is checked.
        "push dates": all(push.created_at for push in c.list_public_pushes(AUTHOR)),
    }


CHECKS: tuple[tuple[str, Callable[[GitHubClient], dict[str, Any]]], ...] = (
    (FLASK, _repository),
    (FLASK, lambda c: {"languages": c.get_languages(FLASK)}),
    (FLASK, _files),
    (FLASK, _community),
    (FLASK, _activity),
    (FLASK, _pull_request_files),
    (HELLO, _issues),
    (HELLO, _comments),
    (
        "repository list of pallets",
        lambda c: {"repositories": c.list_owned_repositories("pallets")[0]},
    ),
    ("repository search", lambda c: {"results": c.search_repositories("topic:flask", 5)[0]}),
    (AUTHOR, _contributions),
)
