"""Stored repositories as candidates (change stored-projects-as-candidates)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from e2e.builders import add_candidate
from feedback.models import DismissedRepository
from jobs.models import SyncJob
from recommendations.models import ScoringConfig
from repositories.models import CandidateDiscovery, RepositoryCandidate
from services.discovery.service import DiscoveryService

from .factories import UserFactory
from .repo_fixtures import mock_repo_api, repo_payload
from .shared_fixtures import developer, make_developer, single_band  # noqa: F401
from .test_discovery_service import mock_search, run
from .test_recommendation_generation import ready_repo

pytestmark = [pytest.mark.django_db, pytest.mark.respx(assert_all_called=False)]

TOOLS = ("developer-tools",)


@pytest.fixture(autouse=True)
def no_analysis(settings) -> None:
    settings.DISCOVERY_MAX_ANALYSES_PER_RUN = 0


@pytest.fixture(autouse=True)
def search(respx_mock):
    return mock_search(respx_mock, {})


def matches() -> dict[str, int | None]:
    """Repository -> place, of the ``stored_match`` records."""
    return dict(
        CandidateDiscovery.objects.filter(source="stored_match").values_list(
            "candidate__repository__full_name", "search_rank"
        )
    )


def test_a_stored_project_of_another_developer_becomes_a_candidate(user, developer) -> None:
    repo = ready_repo(1, "org/tool", topics=TOOLS)
    other = make_developer(UserFactory(), "someone")
    add_candidate(other, repo)
    job = run(user)
    assert matches() == {"org/tool": 1}
    candidate = RepositoryCandidate.objects.get(developer=developer)
    assert candidate.repository == repo
    assert candidate.discoveries.get().query == ""
    assert job.metadata["stored_matches"] == 1


@pytest.mark.parametrize(
    ("limit", "expected"), [(1, {"org/tool": 1}), (5, {"org/tool": 1, "org/lib": 2}), (0, {})]
)
def test_only_the_best_are_added(user, developer, settings, limit: int, expected) -> None:
    settings.DISCOVERY_STORED_MATCHES = limit
    ready_repo(1, "org/lib")
    ready_repo(2, "org/tool", topics=TOOLS)
    ready_repo(3, "org/server", languages=(("Go", 1000),))  # does not fit at all
    run(user)
    assert matches() == expected


@pytest.mark.parametrize(
    ("limit", "expected"), [(1, {"org/tool": 1}), (2, {"org/tool": 1, "a/a": 2})]
)
def test_ranking_in_chunks_keeps_the_best(
    user, developer, settings, monkeypatch, limit: int, expected
) -> None:
    settings.DISCOVERY_STORED_MATCHES = limit
    monkeypatch.setattr("services.discovery.service.RANK_CHUNK", 1)
    ready_repo(1, "org/lib")
    ready_repo(2, "org/tool", topics=TOOLS)
    ready_repo(3, "a/a")  # as good as org/lib, first by name
    run(user)
    assert matches() == expected


def test_next_run_ranks_them_again(user, developer) -> None:
    kept = ready_repo(1, "org/lib")
    gone = ready_repo(2, "org/tool", topics=TOOLS)
    run(user)
    assert matches() == {"org/tool": 1, "org/lib": 2}

    gone.languages.all().delete()
    gone.topics.all().delete()
    run(user)
    assert matches() == {"org/lib": 1}
    assert RepositoryCandidate.objects.filter(repository=kept).count() == 1
    assert RepositoryCandidate.objects.filter(repository=gone).exists()  # until its retention ends


def test_a_project_that_lost_its_place_can_win_it_back(user, developer, settings) -> None:
    settings.DISCOVERY_STORED_MATCHES = 1
    ready_repo(1, "org/lib")
    run(user)
    better = ready_repo(2, "org/tool", topics=TOOLS)
    run(user)
    assert matches() == {"org/tool": 1}  # org/lib is in the pool without a record

    better.languages.all().delete()
    better.topics.all().delete()
    run(user)
    assert matches() == {"org/lib": 1}


def test_a_project_no_search_finds_any_more_is_ranked_again(user, developer) -> None:
    add_candidate(developer, ready_repo(1, "org/lib"), seen=timezone.now() - timedelta(days=20))
    run(user)  # the search does not find it: its record goes
    assert matches() == {}
    run(user)
    assert matches() == {"org/lib": 1}


def test_a_project_a_search_found_takes_no_place(user, developer, settings, respx_mock) -> None:
    settings.DISCOVERY_STORED_MATCHES = 1
    ready_repo(101, "encode/httpx", topics=TOOLS)
    ready_repo(1, "org/lib")
    mock_search(respx_mock, {"language:Python": [repo_payload("encode/httpx", 101)]})
    run(user)
    assert matches() == {"org/lib": 1}


def test_projects_the_user_would_never_get_are_not_added(user, developer) -> None:
    dismissed = ready_repo(1, "org/dismissed")
    DismissedRepository.objects.create(user=user, repository=dismissed)
    ready_repo(2, "octocat/own")
    ready_repo(3, "org/archived", is_archived=True)  # its stored eligibility is out of date
    ready_repo(4, "org/small", stars=5)
    run(user)
    assert matches() == {}


def test_nothing_is_added_without_a_search(user) -> None:
    make_developer(user, skills=(), interests=())
    ready_repo(1, "org/tool", topics=TOOLS)
    job = run(user)
    assert job.steps["search"] == "skipped"
    assert matches() == {}


def test_stale_data_is_analyzed_in_the_same_run(user, developer, settings, respx_mock) -> None:
    settings.DISCOVERY_MAX_ANALYSES_PER_RUN = 5
    repo = ready_repo(1, "org/tool", topics=TOOLS)  # its parts were never fetched
    mock_repo_api(respx_mock, "org/tool", 1)
    job = run(user)
    assert job.metadata["analyzed"] == [repo.pk]


def test_no_usable_scoring_configuration(user, developer) -> None:
    ScoringConfig.objects.update(is_active=False)
    ready_repo(1, "org/tool", topics=TOOLS)
    job = run(user)
    assert (job.steps["pool"], matches()) == ("done", {})


def test_a_repeated_pool_step_adds_the_same(user, developer) -> None:
    ready_repo(1, "org/lib")
    ready_repo(2, "org/tool", topics=TOOLS)
    job = run(user)
    before = matches()
    SyncJob.objects.filter(pk=job.pk).update(
        status="RUNNING", steps={**job.steps, "pool": "pending"}, completed_at=None
    )
    DiscoveryService(SyncJob.objects.get(pk=job.pk), now=timezone.now()).run()
    assert matches() == before == {"org/tool": 1, "org/lib": 2}
