"""github-request-resilience: one quick repeat of a failed request, a response size limit, and
contribution sources that fail separately."""

import gzip

import httpx
import pytest
import respx
from django.test import override_settings

from accounts.models import User
from e2e.builders import make_candidate_repo
from github.models import GitHubProfile
from jobs.models import SyncJob
from repositories.models import Repository, RepositoryLanguage, RepositoryReadme, UserRepository
from services.github.errors import (
    GitHubAuthError,
    GitHubError,
    GitHubRateLimited,
    GitHubResponseTooLarge,
    GitHubTransientError,
)
from services.repositories.analysis import RepositoryAnalysisService

from .repo_fixtures import mock_repo_api
from .test_github_client import client  # noqa: F401  (fixture)
from .test_github_sync import API, job, mock_github, repo_json, run, running_sync_job  # noqa: F401
from .test_github_sync_profile import calls, links, mock_contributions

LANGUAGES = f"{API}/repos/o/r/languages"
README = f"{API}/repos/o/r/readme"
EVENTS = f"{API}/users/octocat/events/public"
SEARCH = f"{API}/search/issues"
CONTRIBUTOR = UserRepository.Relation.CONTRIBUTOR


# --- quick repeat ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "failure", [httpx.Response(502), httpx.ConnectTimeout("t"), httpx.ReadError("r")]
)
@respx.mock
def test_a_failed_request_is_repeated_once(client, failure) -> None:
    route = respx.get(LANGUAGES)
    route.side_effect = [failure, httpx.Response(200, json={"Go": 1})]
    assert client.get_languages("o/r") == {"Go": 1}
    assert route.call_count == 2


@respx.mock
def test_a_second_failure_goes_to_the_job(client) -> None:
    route = respx.get(LANGUAGES).respond(503)
    with pytest.raises(GitHubTransientError):
        client.get_languages("o/r")
    assert route.call_count == 2


@pytest.mark.parametrize(
    ("status", "headers"),
    [
        (401, {}),
        (403, {}),
        (404, {}),
        (429, {}),
        (403, {"X-RateLimit-Remaining": "0"}),
        (503, {"Retry-After": "30"}),
    ],
)
@respx.mock
def test_other_answers_are_not_repeated(client, status: int, headers: dict[str, str]) -> None:
    route = respx.get(LANGUAGES).respond(status, headers=headers)
    with pytest.raises(GitHubError):
        client.get_languages("o/r")
    assert route.call_count == 1


@respx.mock
def test_the_repeat_starts_from_the_original_url(client) -> None:
    renamed = respx.get(LANGUAGES).respond(
        301, headers={"Location": f"{API}/repositories/9/languages"}
    )
    target = respx.get(f"{API}/repositories/9/languages")
    target.side_effect = [httpx.Response(502), httpx.Response(200, json={"Go": 1})]
    assert client.get_languages("o/r") == {"Go": 1}
    assert (renamed.call_count, target.call_count) == (2, 2)


@pytest.mark.django_db
@respx.mock
def test_a_single_hiccup_costs_the_job_nothing(job: SyncJob) -> None:
    mock_github(respx.mock, repos=[repo_json(1)])
    respx.get(f"{API}/users/octocat/repos").side_effect = [
        httpx.Response(502),
        httpx.Response(200, json=[repo_json(1)]),
    ]
    run(job)
    job.refresh_from_db()
    assert set(job.steps.values()) == {"done"}


# --- size limit ------------------------------------------------------------------------------


@override_settings(GITHUB_MAX_RESPONSE_BYTES=50)
@pytest.mark.parametrize("compressed", [False, True])
@respx.mock
def test_a_response_above_the_limit_is_refused_and_not_repeated(client, compressed: bool) -> None:
    body = b'{"Python": 1' + b" " * 5000 + b"}"
    answer = (
        httpx.Response(200, content=gzip.compress(body), headers={"Content-Encoding": "gzip"})
        if compressed
        else httpx.Response(200, content=body)
    )
    route = respx.get(LANGUAGES).mock(return_value=answer)
    with pytest.raises(GitHubResponseTooLarge):
        client.get_languages("o/r")
    assert route.call_count == 1


@respx.mock
def test_a_compressed_response_is_read(client) -> None:
    respx.get(LANGUAGES).respond(
        200, content=gzip.compress(b'{"Go": 5}'), headers={"Content-Encoding": "gzip"}
    )
    assert client.get_languages("o/r") == {"Go": 5}


@override_settings(GITHUB_MAX_RESPONSE_BYTES=10)
@respx.mock
def test_a_large_error_answer_keeps_its_meaning(client) -> None:
    respx.get(LANGUAGES).respond(404, text="x" * 500)
    with pytest.raises(GitHubError, match="404"):
        client.get_languages("o/r")


@override_settings(REPO_README_MAX_BYTES=10)
@pytest.mark.parametrize("tail", ["b" * 40, "é" * 40, "€" * 40, "😀" * 40])
@respx.mock
def test_a_long_readme_is_cut_on_a_character(client, tail: str) -> None:
    text = "a" * 9 + tail
    respx.get(README).respond(200, content=text.encode())
    content = client.get_readme("o/r")
    assert content is not None
    assert text.startswith(content)  # no replacement character
    assert 10 < len(content.encode()) <= 14  # still visibly longer than the limit


@override_settings(REPO_README_MAX_BYTES=10)
@respx.mock
def test_a_readme_of_exactly_the_limit_is_whole(client) -> None:
    respx.get(README).respond(200, text="a" * 10)
    assert client.get_readme("o/r") == "a" * 10


@respx.mock
def test_a_cut_readme_is_reused_only_for_the_same_limit(client) -> None:
    route = respx.get(README)
    route.side_effect = [
        httpx.Response(200, text="a" * 100, headers={"ETag": '"e"'}),
        httpx.Response(304),
        httpx.Response(200, text="a" * 100, headers={"ETag": '"e"'}),
    ]
    with override_settings(REPO_README_MAX_BYTES=10):
        first = client.get_readme("o/r")
        assert client.get_readme("o/r") == first
    with override_settings(REPO_README_MAX_BYTES=50):
        longer = client.get_readme("o/r")
    assert route.calls[1].request.headers["If-None-Match"] == '"e"'
    assert "If-None-Match" not in route.calls[2].request.headers
    assert first is not None and longer is not None and len(longer) > len(first)


@pytest.mark.django_db
@override_settings(REPO_README_MAX_BYTES=10)
@respx.mock
def test_the_profile_readme_is_stored_cut(job: SyncJob, user: User) -> None:
    mock_github(respx.mock, repos=[repo_json(1)], readme="a" * 9 + "é" * 20)
    run(job)
    profile = GitHubProfile.objects.get(user=user)
    assert (profile.has_profile_readme, profile.profile_readme) == (True, "a" * 9)
    job.refresh_from_db()
    assert job.steps["readme"] == "done"


@pytest.mark.django_db
@pytest.mark.respx(assert_all_called=False)
@override_settings(REPO_README_MAX_BYTES=10)
def test_a_cut_candidate_readme_is_marked_truncated(client, respx_mock) -> None:
    repo = make_candidate_repo(7, "encode/httpx")
    mock_repo_api(respx_mock, "encode/httpx", 7)
    respx_mock.get(f"{API}/repos/encode/httpx/readme").respond(200, text="b" * 500)
    RepositoryAnalysisService(client).run(repo.pk, ["readme"])
    stored = RepositoryReadme.objects.get(repository=repo)
    assert (stored.content, stored.truncated) == ("b" * 10, True)


@pytest.mark.django_db
@override_settings(GITHUB_MAX_RESPONSE_BYTES=3000)
@respx.mock
def test_one_oversized_response_skips_only_its_repository(job: SyncJob, user: User) -> None:
    mock_github(respx.mock, repos=[repo_json(1), repo_json(2)])
    padding = {f"Language{n}": n for n in range(400)}
    respx.get(url__regex=rf"{API}/repos/octocat/r\d+/languages").mock(
        side_effect=lambda request: httpx.Response(
            200, json=padding if "/r1/" in request.url.path else {"Go": 1}
        )
    )
    oversized = "[" + " " * 4000 + "]"
    respx.get(f"{API}/repos/octocat/r2/git/trees/HEAD").respond(200, text=oversized)
    respx.get(f"{API}/repos/octocat/r2/contents/").respond(200, text=oversized)  # asked instead
    run(job)
    job.refresh_from_db()
    assert set(job.steps.values()) == {"done"}
    r1, r2 = (Repository.objects.get(full_name=f"octocat/r{n}") for n in (1, 2))
    assert job.metadata["languages_skipped"] == [r1.pk]
    assert job.metadata["dependencies_skipped"] == [r2.pk]
    assert not RepositoryLanguage.objects.filter(repository=r1).exists()
    assert r2.languages.get().language == "Go"


# --- contribution sources --------------------------------------------------------------------


@pytest.mark.django_db
@pytest.mark.parametrize("status", [403, 404])
@respx.mock
def test_unreadable_events_leave_the_pull_requests(job: SyncJob, user: User, status: int) -> None:
    mock_github(respx.mock, repos=[repo_json(1)])
    mock_contributions(respx.mock, prs=["pallets/flask"] * 2)
    respx.get(EVENTS).respond(status, json={"message": "no"})
    run(job)
    job.refresh_from_db()
    assert job.steps["contributions"] == "done"
    assert links(user) == {"pallets/flask": (2, 0)}


@pytest.mark.django_db
@respx.mock
def test_unreadable_events_keep_known_pushes(job: SyncJob, user: User) -> None:
    mock_github(respx.mock, repos=[repo_json(1)])
    mock_contributions(respx.mock, prs=["a/both"], pushes=("a/both", "org/tool", "org/tool"))
    run(job)
    SyncJob.objects.filter(pk=job.pk).update(status="COMPLETED")
    before = UserRepository.objects.get(repository__full_name="a/both").last_contributed_at
    respx.get(EVENTS).respond(404, json={"message": "no"})
    respx.get(f"{API}/repositories/151").respond(
        200, json=repo_json(51, owner="org", full_name="org/tool")
    )
    run(running_sync_job(user))
    assert links(user) == {"a/both": (1, 1), "org/tool": (0, 2)}
    after = UserRepository.objects.get(repository__full_name="a/both").last_contributed_at
    assert before is not None and after == before


@pytest.mark.django_db
@respx.mock
def test_refused_search_keeps_previous_links(job: SyncJob, user: User) -> None:
    mock_github(respx.mock, repos=[repo_json(1)])
    mock_contributions(respx.mock, prs=["pallets/flask"])
    run(job)
    SyncJob.objects.filter(pk=job.pk).update(status="COMPLETED")
    respx.get(SEARCH).respond(403, json={"message": "Forbidden"})
    second = running_sync_job(user)
    run(second)
    second.refresh_from_db()
    assert second.steps["contributions"] == "skipped"
    assert links(user) == {"pallets/flask": (1, 0)}
    assert calls("/users/octocat/events/public") == 1  # not asked after the refusal


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("status", "headers", "error"),
    [(401, {}, GitHubAuthError), (429, {"Retry-After": "60"}, GitHubRateLimited)],
)
@respx.mock
@override_settings(CELERY_TASK_ALWAYS_EAGER=False)  # with a worker: a failed step is retried
def test_events_refused_for_the_token_or_a_limit_still_raise(
    job: SyncJob,
    status: int,
    headers: dict[str, str],
    error: type[Exception],
) -> None:
    mock_github(respx.mock, repos=[repo_json(1)])
    respx.get(EVENTS).respond(status, headers=headers)
    with pytest.raises(error):
        run(job)
