"""Keyword search: query planning, the job, the API and deletion (spec: keyword-search)."""

import logging
from datetime import timedelta
from typing import Any, cast

import pytest
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from core import checks
from developers.models import DeveloperProfile
from e2e.builders import add_candidate, make_candidate_repo, make_issue
from feedback.models import DismissedRepository, SavedRepository
from github.models import GitHubAccount, GitHubProfile
from issues.models import Issue
from jobs.models import SyncJob
from recommendations.models import KeywordSearch, KeywordSearchResult, Recommendation
from repositories.models import Repository, RepositoryCandidate
from services import data_deletion, jobs
from services.discovery.queries import QueryConfig, SkillSignal
from services.errors import JobCancelled
from services.github.errors import GitHubRateLimited
from services.keyword_search import query
from services.keyword_search.service import KeywordSearchService, SearchRefused
from services.ranking import service as ranking
from services.repositories import lifecycle

from .checks_helpers import ids
from .factories import GitHubAccountFactory
from .repo_fixtures import API, mock_repo_api, repo_payload
from .shared_fixtures import assert_view_only, developer, single_band  # noqa: F401
from .test_discovery_service import mock_search

pytestmark = [pytest.mark.django_db, pytest.mark.respx(assert_all_called=False)]

URL = "/api/v1/keyword-search"
TARGETED = '"parser" language:Python'
PLAIN = '"parser"'
LARK = repo_payload("lark-parser/lark", 201)
PARSO = repo_payload("davidhalter/parso", 202)
GO_PARSER = repo_payload("other/goparser", 203, language="Go", topics=["go"])


# --- Keyword and queries ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("parser", "parser"),
        ("  home   automation ", "home automation"),
        ("c++", "c++"),
        ("c#", "c#"),
        ("node.js", "node.js"),
        ("-parser", "-parser"),  # quoted when sent, so not an exclusion
        ("größe", "größe"),
        ("a b c d e", "a b c d e"),
        ("a b c d e f", None),
        ("c", None),
        ("x" * 101, None),
        ("", None),
        ("parser stars:>5", None),
        ('parser" OR "x', None),
        ("a/b", None),
        ("+++", None),
        ("parser --", None),
    ],
)
def test_normalize(text: str, expected: str | None) -> None:
    assert query.normalize(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("encode/httpx", "encode/httpx"),
        (" encode/httpx ", "encode/httpx"),
        ("https://github.com/encode/httpx", "encode/httpx"),
        ("https://github.com/encode/httpx/issues?q=is:open", "encode/httpx"),
        ("https://www.github.com/encode/httpx.git", "encode/httpx"),
        ("github.com/encode/httpx/", "encode/httpx"),
        ("vercel/next.js", "vercel/next.js"),
        ("https://github.com.example.org/encode/httpx", None),
        ("https://user@github.com/encode/httpx", None),
        ("https://[github.com/encode/httpx", None),
        ("ftp://github.com/encode/httpx", None),
        ("https://github.com/encode", None),
        ("encode/httpx client", None),
        ("encode/httpx/issues", None),
        ("encode/..", None),
        ("../user", None),
        ("encode/a?b", None),
        ("parser", None),
    ],
)
def test_project(text: str, expected: str | None) -> None:
    assert query.project(text) == expected
    assert expected is None or query.normalize(text) is None


def config(*bands: tuple[int, int | None]) -> QueryConfig:
    return QueryConfig(10, {}, bands or ((20, None),), 180, 0.3)


def skill(slug: str, confidence: float = 0.8) -> SkillSignal:
    return SkillSignal(slug, confidence, frozenset({"language"}))


def planned(
    keyword: str, *skills: SkillSignal, bands: tuple[tuple[int, int | None], ...] = ()
) -> list[str]:
    queries = query.plan(keyword, skills, login="octocat", now=timezone.now(), cfg=config(*bands))
    assert all(q.endswith("-user:octocat") for q in queries)
    return [q.split(" archived:false")[0] for q in queries]


def test_plan_targets_the_strongest_languages_first() -> None:
    skills = [skill("python", 0.9), skill("rust", 0.7), skill("go", 0.6), skill("java", 0.5)]
    assert planned("parser", *skills, bands=((20, 999), (1000, None))) == [
        '"parser" language:Python language:Rust language:Go',
        '"parser" language:Python language:Rust language:Go',
        PLAIN,
        PLAIN,
    ]


def test_plan_keeps_the_full_star_bands() -> None:
    bands = ((20, 999), (1000, None))
    queries = query.plan(
        "parser", [skill("python")], login="o", now=timezone.now(), cfg=config(*bands)
    )
    stars = [q.split("stars:")[1].split()[0] for q in queries]
    assert stars == ["20..999", ">=1000"] * 2


def test_plan_quotes_every_word() -> None:
    assert planned("NOT found -x") == ['"NOT" "found" "-x"']


def test_language_qualifier_with_a_symbol_is_quoted() -> None:
    assert planned("parser", skill("cpp"))[0] == '"parser" language:"C++"'


def test_plan_without_a_qualifying_language() -> None:
    assert planned("parser", skill("python", 0.1), skill("django")) == [PLAIN]


# --- The job -----------------------------------------------------------------------------


def new_search(user, keyword: str = "parser") -> SyncJob:
    KeywordSearch.objects.filter(developer__user=user).delete()
    job = SyncJob.objects.create(
        user=user,
        job_type="keyword_search",
        status="RUNNING",
        steps=dict.fromkeys(jobs.KEYWORD_SEARCH_STEPS, "pending"),
    )
    KeywordSearch.objects.create(
        developer=DeveloperProfile.objects.get(user=user),
        job=job,
        keyword=keyword,
        started_at=timezone.now(),
    )
    return job


def run(user, keyword: str = "parser") -> KeywordSearch:
    job = new_search(user, keyword)
    KeywordSearchService(job).run()
    SyncJob.objects.filter(pk=job.pk).update(status="COMPLETED")
    return KeywordSearch.objects.get(job=job)


def result_names(search: KeywordSearch) -> list[str]:
    return [r.repository.full_name for r in search.results.order_by("position")]


@pytest.fixture
def apis(respx_mock) -> dict[str, Any]:
    routes = {
        payload["full_name"]: mock_repo_api(respx_mock, payload["full_name"], payload["id"])
        for payload in (LARK, PARSO)
    }
    go = mock_repo_api(
        respx_mock,
        "other/goparser",
        203,
        manifests={"pyproject.toml": "[project]\n"},
        language="Go",
        topics=["go"],
    )
    go["languages"].respond(200, json={"Go": 9000})
    return {**routes, "other/goparser": go}


def test_full_run(user, developer, respx_mock, apis) -> None:
    search_route = mock_search(respx_mock, {TARGETED: [LARK], PLAIN: [GO_PARSER, LARK, PARSO]})
    search = run(user)

    assert search_route.call_count == 2
    assert set(result_names(search)) == {"lark-parser/lark", "davidhalter/parso"}
    assert (search.analyzed_count, search.left_out_count) == (3, 1)  # the Go project
    search.job.refresh_from_db()
    assert set(search.job.steps.values()) == {"done"}
    assert search.job.metadata["github_usage"]["requests"] == len(respx_mock.calls)
    first = search.results.order_by("position").first()
    assert first is not None and first.match_label
    assert first.reasons and first.reasons[0].keys() == {"type", "text", "detail"}
    assert {t["slug"] for t in first.technologies if t["matched"]} == {"python"}
    # Recommendations are unaffected: nothing joins the pool.
    assert not RepositoryCandidate.objects.exists()
    assert not Recommendation.objects.exists()


def test_nothing_matches(user, developer, respx_mock, apis) -> None:
    mock_search(respx_mock, {PLAIN: [GO_PARSER]})
    search = run(user)
    assert result_names(search) == []
    assert (search.analyzed_count, search.left_out_count) == (1, 1)


@pytest.mark.parametrize("partly", [True, False])
def test_search_answered_only_in_part(
    signed_in_client: APIClient, user, developer, respx_mock, partly: bool
) -> None:
    respx_mock.get(f"{API}/search/repositories").respond(
        200, json={"items": [], "incomplete_results": partly}
    )
    assert run(user).incomplete is partly
    assert signed_in_client.get(URL).json()["incomplete"] is partly


@override_settings(KEYWORD_SEARCH_MAX_REPOSITORIES=2)
def test_cap_takes_the_searches_in_turn(user, developer, respx_mock, apis) -> None:
    mock_search(respx_mock, {TARGETED: [LARK, PARSO], PLAIN: [GO_PARSER]})
    run(user)
    # First of each search, not the first two of one.
    assert set(Repository.objects.values_list("full_name", flat=True)) == {
        "lark-parser/lark",
        "other/goparser",
    }


def test_filtered_and_dismissed_are_not_chosen(user, developer, respx_mock, apis) -> None:
    mock_search(respx_mock, {PLAIN: [LARK, PARSO]})
    run(user)
    DismissedRepository.objects.create(
        user=user, repository=Repository.objects.get(full_name="davidhalter/parso")
    )
    unlicensed = repo_payload("x/nolicense", 204, license=None)
    mock_search(respx_mock, {PLAIN: [unlicensed, PARSO, LARK]})
    search = run(user)
    assert result_names(search) == ["lark-parser/lark"]
    assert search.analyzed_count == 1
    assert not Repository.objects.filter(github_id=204).exists()


def test_fresh_repository_is_not_fetched_again(user, developer, respx_mock, apis) -> None:
    mock_search(respx_mock, {PLAIN: [LARK]})
    run(user)
    fetched = apis["lark-parser/lark"]["metadata"].call_count
    assert result_names(run(user)) == ["lark-parser/lark"]
    assert apis["lark-parser/lark"]["metadata"].call_count == fetched


@pytest.mark.parametrize(
    "state",
    [
        {"lifecycle": "fetching"},  # another job is analyzing it
        {
            "lifecycle": "failed",
            "is_eligible": False,
            "ineligible_reason": "repository_unavailable",
        },
    ],
)
def test_a_repository_that_was_not_analyzed_is_not_called_a_misfit(
    user, developer, respx_mock, apis, state: dict[str, Any]
) -> None:
    now = timezone.now()
    make_candidate_repo(201, "lark-parser/lark", claimed_at=now, lifecycle_changed_at=now, **state)
    mock_search(respx_mock, {PLAIN: [LARK, PARSO, GO_PARSER]})
    search = run(user)
    assert result_names(search) == ["davidhalter/parso"]
    assert (search.analyzed_count, search.left_out_count, search.unchecked_count) == (2, 1, 1)


def test_takes_over_a_repository_a_dead_worker_was_analyzing(
    user, developer, respx_mock, apis
) -> None:
    make_candidate_repo(
        201,
        "lark-parser/lark",
        lifecycle="fetching",
        claimed_at=timezone.now() - timedelta(hours=1),
    )
    mock_search(respx_mock, {PLAIN: [LARK]})
    search = run(user)
    assert result_names(search) == ["lark-parser/lark"]
    assert search.unchecked_count == 0


def test_every_search_refused(user, developer, respx_mock) -> None:
    respx_mock.get(f"{API}/search/repositories").respond(422, json={"message": "Invalid"})
    with pytest.raises(SearchRefused):
        KeywordSearchService(new_search(user)).run()


def test_resumes_without_searching_again(user, developer, respx_mock, apis, settings) -> None:
    settings.DISCOVERY_ANALYSIS_CONCURRENCY = 1
    search_route = mock_search(respx_mock, {PLAIN: [LARK, PARSO]})
    readme = apis["davidhalter/parso"]["readme"]
    readme.respond(429, headers={"Retry-After": "60"})
    job = new_search(user)
    with pytest.raises(GitHubRateLimited):
        KeywordSearchService(job).run()
    assert job.steps == {"search": "done", "analysis": "failed", "ranking": "pending"}
    searches = search_route.call_count
    done = apis["lark-parser/lark"]["languages"].call_count
    assert not KeywordSearchResult.objects.exists()

    readme.respond(200, text="# parso")
    job = SyncJob.objects.get(pk=job.pk)
    KeywordSearchService(job).run()
    assert search_route.call_count == searches
    assert apis["lark-parser/lark"]["languages"].call_count == done
    assert KeywordSearchResult.objects.count() == 2


def test_cancelled_search_writes_no_results(user, developer, respx_mock, apis, monkeypatch) -> None:
    mock_search(respx_mock, {PLAIN: [LARK]})
    job = new_search(user)
    original = ranking.rank_stored

    def rank_then_delete(*args: Any, **kwargs: Any) -> Any:
        ranked = original(*args, **kwargs)
        data_deletion.delete_github_data(user)
        return ranked

    monkeypatch.setattr("services.keyword_search.service.rank_stored", rank_then_delete)
    with pytest.raises(JobCancelled):
        KeywordSearchService(job).run()
    assert not KeywordSearch.objects.exists()
    assert not KeywordSearchResult.objects.exists()


def test_keyword_is_never_logged(user, developer, respx_mock, caplog) -> None:
    caplog.set_level(logging.DEBUG, logger="services")
    caplog.set_level(logging.DEBUG, logger="recommendations")
    respx_mock.get(f"{API}/search/repositories").respond(422, json={"message": "Invalid"})
    job = new_search(user, "zebrafish")
    SyncJob.objects.filter(pk=job.pk).update(status="PENDING")
    from recommendations.tasks import search_by_keyword

    search_by_keyword.apply(args=(job.pk,))
    job.refresh_from_db()
    assert (job.status, job.error_code) == ("FAILED", "search_refused")
    assert "zebrafish" not in caplog.text
    assert "zebrafish" not in job.error_detail


# --- One project ---------------------------------------------------------------------------


def check_project(user, name: str = "lark-parser/lark") -> KeywordSearch:
    search = run(user, name)
    assert not RepositoryCandidate.objects.exists()
    assert search.results.count() == (1 if search.outcome == "match" else 0)
    return search


def test_project_that_fits_whatever_its_stars(user, developer, respx_mock) -> None:
    search_route = mock_search(respx_mock, {})
    mock_repo_api(respx_mock, "lark-parser/lark", 201, stargazers_count=1)
    assert check_project(user).outcome == "match"
    assert not search_route.called


@pytest.mark.parametrize(
    ("payload", "outcome"),
    [
        ({"archived": True}, "archived"),
        ({"fork": True}, "fork"),
        ({"license": None}, "no_license"),
        ({"pushed_at": "2020-01-01T00:00:00Z"}, "inactive"),
        ({"language": None}, "not_code"),
    ],
)
def test_project_ruled_out_by_its_github_data(
    user, developer, respx_mock, payload: dict[str, Any], outcome: str
) -> None:
    routes = mock_repo_api(respx_mock, "lark-parser/lark", 201, **payload)
    assert check_project(user).outcome == outcome
    assert not routes["readme"].called
    assert not Repository.objects.exists()


@pytest.mark.parametrize("keyword", ["lark-parser/lark", "parser"])
def test_reason_that_is_no_longer_true(user, developer, respx_mock, apis, keyword: str) -> None:
    mock_search(respx_mock, {PLAIN: [LARK]})
    run(user)
    # Archived when it was analyzed; every part is still fresh, so it is not analyzed again.
    Repository.objects.update(
        is_archived=True, is_eligible=False, ineligible_reason="archived", lifecycle="indexed"
    )
    fetched = apis["lark-parser/lark"]["readme"].call_count
    assert result_names(run(user, keyword)) == ["lark-parser/lark"]
    assert apis["lark-parser/lark"]["readme"].call_count == fetched


def test_project_of_the_user(user, developer, respx_mock) -> None:
    login = GitHubProfile.objects.get(user=user).login
    mock_repo_api(respx_mock, f"{login}/tool", 201)
    assert check_project(user, f"{login}/tool").outcome == "own_repository"


def test_project_that_is_dismissed(user, developer, respx_mock, apis) -> None:
    repo = make_candidate_repo(201, "lark-parser/lark")
    DismissedRepository.objects.create(user=user, repository=repo)
    assert check_project(user).outcome == "dismissed"


def test_checked_project_restored_since(
    signed_in_client: APIClient, user, developer, respx_mock, apis
) -> None:
    repo = make_candidate_repo(201, "lark-parser/lark")
    hidden = DismissedRepository.objects.create(user=user, repository=repo)
    search = check_project(user)

    def outcome() -> str:
        return str(signed_in_client.get(URL).json()["outcome"])

    Repository.objects.filter(pk=repo.pk).update(full_name="lark-parser/renamed")
    assert outcome() == "dismissed"
    hidden.delete()
    assert outcome() == "restored"
    SyncJob.objects.filter(pk=search.job_id).update(metadata={})  # a search from before
    assert outcome() == "dismissed"


def test_project_not_on_github(user, developer, respx_mock) -> None:
    respx_mock.get(f"{API}/repos/lark-parser/lark").respond(404, json={"message": "Not Found"})
    assert check_project(user).outcome == "not_found"


def test_project_found_to_be_a_list_by_its_analysis(user, developer, respx_mock) -> None:
    routes = mock_repo_api(
        respx_mock, "org/awesome-tools", 201, manifests={"pyproject.toml": "[project]\n"}
    )
    assert check_project(user, "org/awesome-tools").outcome == "not_code"
    assert routes["readme"].called


def test_project_that_does_not_fit(user, developer, respx_mock, apis) -> None:
    search = check_project(user, "other/goparser")
    assert (search.outcome, search.left_out_count) == ("no_match", 1)


def test_project_another_job_is_analyzing(user, developer, respx_mock, apis) -> None:
    make_candidate_repo(201, "lark-parser/lark", lifecycle="fetching", claimed_at=timezone.now())
    search = check_project(user)
    assert (search.outcome, search.unchecked_count) == ("unchecked", 1)


def test_renamed_project(user, developer, respx_mock, apis) -> None:
    respx_mock.get(f"{API}/repos/old/lark").respond(
        301, headers={"Location": f"{API}/repos/lark-parser/lark"}
    )
    search = check_project(user, "old/lark")
    assert (search.outcome, result_names(search)) == ("match", ["lark-parser/lark"])


def test_project_check_resumes_after_a_rate_limit(user, developer, respx_mock, apis) -> None:
    readme = apis["lark-parser/lark"]["readme"]
    readme.respond(429, headers={"Retry-After": "60"})
    job = new_search(user, "lark-parser/lark")
    with pytest.raises(GitHubRateLimited):
        KeywordSearchService(job).run()
    readme.respond(200, text="# lark")
    KeywordSearchService(SyncJob.objects.get(pk=job.pk)).run()
    assert KeywordSearch.objects.get().outcome == "match"


@pytest.mark.parametrize("status", [404, 401, 451])
def test_project_name_is_never_logged(user, developer, respx_mock, caplog, status: int) -> None:
    from recommendations.tasks import search_by_keyword

    for name in ("services", "recommendations", "jobs"):
        caplog.set_level(logging.DEBUG, logger=name)
    respx_mock.get(f"{API}/repos/zebra/fish").respond(status, json={"message": "No"})
    job = new_search(user, "zebra/fish")
    SyncJob.objects.filter(pk=job.pk).update(status="PENDING")
    search_by_keyword.apply(args=(job.pk,))
    job.refresh_from_db()
    assert job.status == ("FAILED" if status == 401 else "COMPLETED")
    assert "zebra" not in caplog.text


def test_name_of_a_project_whose_analysis_fails_is_not_logged(
    user, developer, respx_mock, caplog
) -> None:
    caplog.set_level(logging.DEBUG, logger="services")
    routes = mock_repo_api(respx_mock, "zebra/fish", 201)
    routes["readme"].respond(403, json={"message": "No"})
    assert check_project(user, "zebra/fish").outcome == "unchecked"
    assert "failed: forbidden" in caplog.text
    assert "zebra" not in caplog.text


def test_private_project_is_not_found_and_not_stored(user, developer, respx_mock) -> None:
    routes = mock_repo_api(respx_mock, "lark-parser/lark", 201, private=True)
    assert check_project(user).outcome == "not_found"
    assert not routes["readme"].called
    assert not Repository.objects.exists()


# --- API -----------------------------------------------------------------------------------


def post(client: APIClient, keyword: Any = "parser") -> Any:
    return client.post(URL, {"keyword": keyword}, format="json")


def error_code(response: Any) -> str:
    return cast(str, response.json()["error"]["code"])


def test_start(signed_in_client: APIClient, user, developer, respx_mock) -> None:
    response = post(signed_in_client, "  home  automation ")
    assert response.status_code == 202
    body = response.json()
    assert (body["job_type"], body["status"]) == ("keyword_search", "PENDING")
    assert body["steps"] == dict.fromkeys(jobs.KEYWORD_SEARCH_STEPS, "pending")
    assert not respx_mock.calls
    search = KeywordSearch.objects.get(developer=developer)
    assert (search.keyword, search.job_id) == ("home automation", body["id"])


def test_start_without_redis_runs_inline(
    signed_in_client: APIClient,
    developer,
    respx_mock,
    apis,
    django_capture_on_commit_callbacks,
) -> None:
    mock_search(respx_mock, {PLAIN: [LARK]})
    with django_capture_on_commit_callbacks(execute=True):
        assert post(signed_in_client).status_code == 202
    body = signed_in_client.get(URL).json()
    assert (body["job"]["status"], len(body["results"])) == ("COMPLETED", 1)


@pytest.mark.parametrize("keyword", ["", "c", "x" * 101, "parser stars:>5", None, "a\x00b"])
def test_invalid_keyword(signed_in_client: APIClient, developer, keyword) -> None:
    response = post(signed_in_client, keyword)
    assert (response.status_code, error_code(response)) == (400, "validation_error")
    assert not SyncJob.objects.exists()


def test_start_with_an_address_keeps_only_the_project(
    signed_in_client: APIClient, developer
) -> None:
    address = f"https://github.com/{'o' * 39}/{'n' * 100}/issues?q=is:open"
    assert post(signed_in_client, address).status_code == 202
    assert KeywordSearch.objects.get().keyword == f"{'o' * 39}/{'n' * 100}"


def test_outcome_is_shown_once_the_job_completed(
    signed_in_client: APIClient, user, developer
) -> None:
    assert signed_in_client.get(URL).json()["outcome"] is None
    job = new_search(user, "org/tool")
    KeywordSearch.objects.update(outcome="archived")
    assert signed_in_client.get(URL).json()["outcome"] is None
    SyncJob.objects.filter(pk=job.pk).update(status="COMPLETED")
    assert signed_in_client.get(URL).json()["outcome"] == "archived"
    KeywordSearch.objects.update(outcome="")
    assert signed_in_client.get(URL).json()["outcome"] is None


def test_refused_without_profile(signed_in_client: APIClient) -> None:
    response = post(signed_in_client)
    assert (response.status_code, error_code(response)) == (409, "not_analyzed")


def test_refused_without_github(signed_in_client: APIClient, user, developer) -> None:
    GitHubAccount.objects.filter(user=user).delete()
    response = post(signed_in_client)
    assert (response.status_code, error_code(response)) == (409, "github_not_connected")


@pytest.mark.parametrize(
    ("job_type", "code"),
    [
        ("keyword_search", "search_running"),
        ("github_profile_sync", "discovery_running"),
        ("profile_analysis", "discovery_running"),
        ("repository_discovery", "discovery_running"),
    ],
)
def test_refused_while_running(
    signed_in_client: APIClient, user, developer, job_type: str, code: str
) -> None:
    SyncJob.objects.create(user=user, job_type=job_type, status="RUNNING")
    response = post(signed_in_client)
    assert (response.status_code, error_code(response)) == (409, code)
    assert SyncJob.objects.count() == 1


def test_concurrent_start_is_refused(
    signed_in_client: APIClient, user, developer, monkeypatch
) -> None:
    # The other request's job appears after this one's checks.
    other = SyncJob.objects.create(user=user, job_type="recommendation_generation")
    monkeypatch.setattr(jobs, "_start_job", lambda *args: (other, False))
    response = post(signed_in_client)
    assert (response.status_code, error_code(response)) == (409, "search_running")


def test_cooldown_counts_failed_searches(signed_in_client: APIClient, user, developer) -> None:
    job = new_search(user)
    SyncJob.objects.filter(pk=job.pk).update(
        status="FAILED", created_at=timezone.now() - timedelta(seconds=60)
    )
    response = post(signed_in_client, "compiler")
    assert (response.status_code, error_code(response)) == (429, "search_cooldown")
    assert 230 <= int(response.headers["Retry-After"]) <= 240
    assert KeywordSearch.objects.get().keyword == "parser"


def test_new_search_replaces_the_previous_one(
    signed_in_client: APIClient, user, developer, respx_mock, apis, settings
) -> None:
    settings.KEYWORD_SEARCH_COOLDOWN_SECONDS = 0
    mock_search(respx_mock, {PLAIN: [LARK]})
    run(user)
    assert post(signed_in_client, "compiler").status_code == 202
    assert KeywordSearch.objects.get().keyword == "compiler"
    assert signed_in_client.get(URL).json()["results"] == []


def test_results(
    signed_in_client: APIClient, user, developer, respx_mock, apis, django_assert_num_queries
) -> None:
    mock_search(respx_mock, {PLAIN: [LARK, PARSO, GO_PARSER]})
    run(user)
    body = signed_in_client.get(URL).json()
    assert body["keyword"] == "parser"
    assert body["job"]["status"] == "COMPLETED"
    assert (body["analyzed_count"], body["left_out_count"]) == (3, 1)
    assert len(body["results"]) == 2
    assert set(body["results"][0]) == {
        "repository_id",
        "repository",
        "match_label",
        "technologies",
        "reasons",
        "activity_label",
        "relevant_issue_count",
        "issues",
        "saved",
    }
    assert body["hidden_count"] == 0

    hidden = body["results"][0]["repository_id"]
    DismissedRepository.objects.create(user=user, repository_id=hidden)
    SavedRepository.objects.create(user=user, repository_id=body["results"][1]["repository_id"])
    after = signed_in_client.get(URL).json()
    assert [(r["repository_id"], r["saved"]) for r in after["results"]] == [
        (body["results"][1]["repository_id"], True)
    ]
    assert after["hidden_count"] == 1
    # Session, user, search with job, results with repository, topics, hidden results.
    with django_assert_num_queries(6):
        signed_in_client.get(URL)


def test_relevant_issues_of_the_results(
    signed_in_client: APIClient, user, developer, respx_mock, apis, django_assert_num_queries
) -> None:
    mock_search(respx_mock, {PLAIN: [LARK, PARSO]})
    run(user)
    for repo in Repository.objects.all():
        for number in (1, 2):
            make_issue(
                repo,
                number,
                technologies=[{"slug": "python", "source": "title"}],
                contribution_type="bug_fix",
            )
    search = run(user)  # both are fresh, so their issues are not read again
    result = search.results.order_by("position").first()
    assert result is not None and len(result.issue_ids) == result.relevant_issue_count == 2

    closed, left = (Issue.objects.get(pk=pk) for pk in result.issue_ids)
    closed.delete()
    with django_assert_num_queries(7):  # one for the issues of every result
        first = signed_in_client.get(URL).json()["results"][0]
    assert first["issues"] == [
        {
            "number": left.number,
            "title": left.title,
            "contribution_type": "bug_fix",
            "url": left.html_url,
        }
    ]
    KeywordSearchResult.objects.update(issue_ids=[])  # a search from before they were stored
    first = signed_in_client.get(URL).json()["results"][0]
    assert (first["issues"], first["relevant_issue_count"]) == ([], 2)


def test_a_result_that_lost_its_name_is_hidden(
    signed_in_client: APIClient, user, developer, respx_mock, apis
) -> None:
    mock_search(respx_mock, {PLAIN: [LARK, PARSO]})
    run(user)
    lifecycle.release_name("lark-parser/lark", 999)  # another repository has the name now
    body = signed_in_client.get(URL).json()
    assert [r["repository"]["full_name"] for r in body["results"]] == ["davidhalter/parso"]
    assert body["hidden_count"] == 0  # the user hid nothing


def test_never_searched(signed_in_client: APIClient) -> None:
    assert signed_in_client.get(URL).json() == {
        "job": None,
        "keyword": None,
        "started_at": None,
        "analyzed_count": 0,
        "left_out_count": 0,
        "unchecked_count": 0,
        "incomplete": False,
        "outcome": None,
        "hidden_count": 0,
        "results": [],
    }


def test_other_users_search_is_invisible(user, developer, api_client: APIClient) -> None:
    new_search(user)
    api_client.force_login(cast(GitHubAccount, GitHubAccountFactory()).user)
    assert api_client.get(URL).json()["keyword"] is None


def test_signed_out_and_csrf(
    api_client: APIClient, csrf_client: APIClient, user, developer
) -> None:
    assert api_client.get(URL).status_code == 401
    assert post(api_client).status_code == 401
    csrf_client.force_login(user)
    assert post(csrf_client).status_code == 403


# --- Deletion, admin, settings ------------------------------------------------------------


def test_deletion_removes_the_search_and_its_orphans(user, developer, respx_mock, apis) -> None:
    mock_search(respx_mock, {PLAIN: [LARK, PARSO]})
    search = run(user)
    other = cast(GitHubAccount, GitHubAccountFactory()).user
    DeveloperProfile.objects.create(user=other, analyzed_at=timezone.now())
    theirs = KeywordSearch.objects.get(job=new_search(other))
    lark = Repository.objects.get(full_name="lark-parser/lark")
    KeywordSearchResult.objects.create(
        search=theirs, repository=lark, position=1, match_label="good"
    )

    counts = data_deletion.delete_github_data(user)
    assert counts["keyword_searches"] == 1
    assert not KeywordSearch.objects.filter(pk=search.pk).exists()
    assert not Repository.objects.filter(full_name="davidhalter/parso").exists()
    assert result_names(theirs) == ["lark-parser/lark"]


def test_pooled_result_leaves_the_pool_alone(user, developer, respx_mock, apis) -> None:
    mock_search(respx_mock, {PLAIN: [LARK]})
    run(user)
    candidate = add_candidate(developer, Repository.objects.get(full_name="lark-parser/lark"))
    before = candidate.last_seen_at
    run(user)
    candidate.refresh_from_db()
    assert candidate.last_seen_at == before
    assert candidate.discoveries.count() == 1


def test_admin_is_view_only(admin_user) -> None:
    assert_view_only(KeywordSearch, admin_user)


@pytest.mark.parametrize(
    ("name", "value", "check_id"),
    [
        ("KEYWORD_SEARCH_MAX_REPOSITORIES", 0, "core.E020"),
        ("KEYWORD_SEARCH_COOLDOWN_SECONDS", -1, "core.E050"),
    ],
)
def test_settings_are_checked(name: str, value: int, check_id: str) -> None:
    assert ids(checks.sync_github_config_check()) == []
    with override_settings(**{name: value}):
        assert ids(checks.sync_github_config_check()) == [check_id]
