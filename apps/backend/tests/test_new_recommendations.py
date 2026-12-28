"""refresh-result-cues: which recommendations are marked as new."""

from datetime import datetime, timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from jobs.models import SyncJob
from recommendations.models import Recommendation
from repositories.models import Repository
from services.ranking.service import RecommendationService

from .test_recommendation_generation import developer, pool  # noqa: F401

pytestmark = pytest.mark.django_db

LIST = "/api/v1/recommendations"


def at(minutes: int) -> datetime:
    """A moment of the story below, in the past and in order."""
    return timezone.now() - timedelta(hours=3) + timedelta(minutes=minutes)


def completed(user: User, job_type: str, started: int) -> SyncJob:
    return SyncJob.objects.create(
        user=user,
        job_type=job_type,
        status="COMPLETED",
        started_at=at(started),
        completed_at=at(started + 1),
    )


def sync(user: User, minutes: int) -> None:
    completed(user, "github_profile_sync", minutes)


def generate(user: User, minutes: int) -> None:
    job = SyncJob.objects.create(
        user=user, job_type="recommendation_generation", status="RUNNING", started_at=at(minutes)
    )
    RecommendationService(job, now=at(minutes)).run()
    SyncJob.objects.filter(pk=job.pk).update(status="COMPLETED", completed_at=at(minutes + 1))


def in_pool(repo: Repository, eligible: bool) -> None:
    lifecycle = "recommendable" if eligible else "indexed"
    Repository.objects.filter(pk=repo.pk).update(lifecycle=lifecycle, is_eligible=eligible)


def new_ids(client: APIClient) -> set[int]:
    """Repositories marked in the list; the detail page always agrees."""
    results = client.get(LIST).json()["results"]
    assert results
    for item in results:
        assert client.get(f"{LIST}/{item['id']}").json()["is_new"] is item["is_new"]
    return {item["repository_id"] for item in results if item["is_new"]}


def test_nothing_is_new_after_the_first_run(
    signed_in_client: APIClient,
    user: User,
    developer,
    pool,
) -> None:
    sync(user, 0)
    generate(user, 10)
    assert new_ids(signed_in_client) == set()


def test_what_a_refresh_added_is_new_until_the_next_one(
    signed_in_client: APIClient,
    user: User,
    developer,
    pool,
) -> None:
    added = pool["django"]
    in_pool(added, False)
    sync(user, 0)
    generate(user, 10)
    in_pool(added, True)
    sync(user, 20)
    generate(user, 30)
    assert new_ids(signed_in_client) == {added.pk}

    generate(user, 40)  # a background generation keeps the time the project entered
    assert new_ids(signed_in_client) == {added.pk}

    sync(user, 50)
    assert new_ids(signed_in_client) == set()


def test_a_background_generation_between_syncs_adds_a_new_one(
    signed_in_client: APIClient,
    user: User,
    developer,
    pool,
) -> None:
    added = pool["django"]
    in_pool(added, False)
    generate(user, 0)
    sync(user, 10)
    generate(user, 20)
    in_pool(added, True)
    generate(user, 60)
    assert new_ids(signed_in_client) == {added.pk}


def test_a_project_that_left_and_came_back_is_new_again(
    signed_in_client: APIClient,
    user: User,
    developer,
    pool,
) -> None:
    generate(user, 0)
    in_pool(pool["django"], False)
    generate(user, 10)
    in_pool(pool["django"], True)
    sync(user, 20)
    generate(user, 30)
    assert new_ids(signed_in_client) == {pool["django"].pk}


def test_a_row_without_the_time_is_not_new(
    signed_in_client: APIClient,
    user: User,
    developer,
    pool,
) -> None:
    generate(user, 0)
    sync(user, 10)
    Recommendation.objects.update(first_recommended_at=None)
    assert new_ids(signed_in_client) == set()
