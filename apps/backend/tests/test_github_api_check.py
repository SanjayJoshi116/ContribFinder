"""github-api-version-2026: the version every request names, and the weekly check."""

from io import StringIO
from typing import Any

import httpx
import pytest
import respx
from django.core.management import call_command
from django.core.management.base import CommandError

from services.github import api_check
from services.github import client as client_module
from services.github.client import GitHubClient

from .repo_fixtures import comment_payload, issue_payload, repo_payload

API = "https://api.github.com"
FLASK = f"{API}/repos/{api_check.FLASK}"
TOKEN = "ghs_check_secret"
NOW = "2026-12-01T10:00:00Z"

REPO = repo_payload("pallets/flask", 1, created_at=NOW, updated_at=NOW)
ISSUE = issue_payload(1, comments=2)
FILES = ("contributing", "code_of_conduct_file", "pull_request_template")
GUIDE = "https://github.com/pallets/flask/blob/main/CONTRIBUTING.md"
PULL = {"number": 5, "repository_url": f"{API}/repos/o/r", "pull_request": {"merged_at": NOW}}


@pytest.fixture
def answers(respx_mock: respx.MockRouter, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Every request of the check, answered in full; tests change one of them."""
    monkeypatch.setenv("GITHUB_TOKEN", TOKEN)
    community = {name: {"url": "x", "html_url": GUIDE} for name in FILES}
    bodies = {
        f"{API}/versions": ["2026-03-10", "2022-11-28"],
        FLASK: REPO,
        f"{FLASK}/languages": {"Python": 9},
        f"{FLASK}/contents/": [{"name": "pyproject.toml", "type": "file", "size": 9}],
        f"{FLASK}/git/trees/HEAD": {
            "tree": [{"path": "src/app.py", "type": "blob", "mode": "100644", "size": 3}],
            "truncated": False,
        },
        f"{FLASK}/community/profile": {"files": community},
        f"{FLASK}/commits": [{"sha": "x"}],
        f"{FLASK}/contributors": [{"id": 1}],
        f"{FLASK}/pulls": [{"created_at": NOW, "updated_at": NOW, "merged_at": None}],
        f"{FLASK}/pulls/{api_check.FLASK_PULL}/files": [{"filename": "src/app.py"}],
        f"{FLASK}/releases/latest": {"published_at": NOW},
        f"{FLASK}/labels": [{"name": "bug"}],
        f"{API}/repos/{api_check.HELLO}/issues": [ISSUE],
        f"{API}/repos/{api_check.HELLO}/issues/comments": [comment_payload(1, "Hi")],
        f"{API}/users/pallets/repos": [REPO],
        f"{API}/search/repositories": {"items": [REPO]},
        f"{API}/search/issues": {"items": [PULL]},
    }
    routes: dict[str, Any] = {
        url: respx_mock.get(url).respond(200, json=body) for url, body in bodies.items()
    }
    for path in ("contents/pyproject.toml", "readme"):
        routes[path] = respx_mock.get(f"{FLASK}/{path}").respond(200, text="text")
    routes["events"] = respx_mock.get(url__regex=r".*/events/public.*").respond(200, json=[])
    return routes


def check() -> str:
    out = StringIO()
    call_command("check_github_api", stdout=out)
    return out.getvalue()


def failure() -> tuple[int, str]:
    with pytest.raises(CommandError) as raised:
        check()
    assert TOKEN not in str(raised.value)
    return raised.value.returncode, str(raised.value)


def test_all_fine(answers: dict[str, Any]) -> None:
    output = check()
    assert "every checked value" in output and "newer" not in output


@pytest.mark.parametrize("field", ["topics", "license", "language", "pushed_at"])
def test_a_missing_field_is_named(answers: dict[str, Any], field: str) -> None:
    answers[FLASK].respond(200, json={k: v for k, v in REPO.items() if k != field})
    code, message = failure()
    assert code == 1
    names = {"license": "license_spdx", "language": "primary_language"}
    assert message == f"pallets/flask: no {names.get(field, field)}"


def test_missing_pull_request_details_are_named(answers: dict[str, Any]) -> None:
    unnumbered = {k: v for k, v in PULL.items() if k != "number"}
    answers[f"{API}/search/issues"].respond(200, json={"items": [unnumbered]})
    answers[f"{FLASK}/pulls/{api_check.FLASK_PULL}/files"].respond(200, json=[])
    code, message = failure()
    assert code == 1
    assert "no pull request numbers" in message and "no changed files" in message


def test_missing_author_association_is_named(answers: dict[str, Any]) -> None:
    issue = {k: v for k, v in ISSUE.items() if k != "author_association"}
    answers[f"{API}/repos/{api_check.HELLO}/issues"].respond(200, json=[issue])
    code, message = failure()
    assert code == 1 and "no issue author associations" in message


def test_missing_guide_address_is_named(answers: dict[str, Any]) -> None:
    community = {name: {"url": "x"} for name in FILES}
    answers[f"{FLASK}/community/profile"].respond(200, json={"files": community})
    code, message = failure()
    assert code == 1 and message == "pallets/flask: no contributing guide address"


def test_a_removed_address_is_a_difference(answers: dict[str, Any]) -> None:
    answers[f"{FLASK}/languages"].respond(404)
    code, message = failure()
    assert code == 1 and "languages returned 404" in message


def test_an_unsupported_version_names_both(answers: dict[str, Any]) -> None:
    answers[f"{API}/versions"].respond(200, json=["2030-01-01", "2028-05-05"])
    code, message = failure()
    assert code == 1
    assert all(v in message for v in ("2026-03-10", "2030-01-01", "2028-05-05"))


def test_a_newer_version_is_only_a_notice(answers: dict[str, Any]) -> None:
    answers[f"{API}/versions"].respond(200, json=["2028-05-05", "2026-03-10"])
    assert "2028-05-05" in check()


@pytest.mark.parametrize(
    "answer",
    [
        httpx.Response(503),
        httpx.Response(429, headers={"Retry-After": "60"}),
        httpx.Response(401),
    ],
    ids=["down", "rate-limited", "token-refused"],
)
def test_could_not_check(answers: dict[str, Any], answer: httpx.Response) -> None:
    answers[f"{FLASK}/community/profile"].mock(return_value=answer)
    code, message = failure()
    assert code == 2 and message.startswith("Could not check")


def test_without_a_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    assert failure()[0] == 2


@respx.mock
def test_a_stored_answer_of_another_version_is_not_used(monkeypatch: pytest.MonkeyPatch) -> None:
    route = respx.get(f"{FLASK}/languages").respond(200, json={"Go": 1}, headers={"ETag": '"e"'})
    with GitHubClient(TOKEN, cache_scope="versions") as client:
        monkeypatch.setattr(client_module, "API_VERSION", "2022-11-28")
        client.get_languages(api_check.FLASK)
        monkeypatch.undo()
        client.get_languages(api_check.FLASK)
        assert "If-None-Match" not in route.calls.last.request.headers
        client.get_languages(api_check.FLASK)
        assert route.calls.last.request.headers["If-None-Match"] == '"e"'
