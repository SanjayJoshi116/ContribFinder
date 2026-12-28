"""show-past-contributions: projects the user has already contributed to."""

from typing import Any

import pytest
from rest_framework.test import APIClient

from accounts.models import User
from feedback.models import SavedRepository
from recommendations.models import Recommendation
from repositories.models import Repository, UserRepository

from .factories import UserFactory
from .test_recommendation_generation import developer, generate, pool  # noqa: F401

pytestmark = pytest.mark.django_db

LIST = "/api/v1/recommendations"


@pytest.fixture
def repo(user: User, developer, pool) -> Repository:
    """A recommended and saved project."""
    generate(user)
    found: Repository = pool["django"]
    SavedRepository.objects.create(user=user, repository=found)
    return found


def contribute(user: User, repo: Repository, prs: int | None, pushes: int | None) -> None:
    UserRepository.objects.create(
        user=user,
        repository=repo,
        relation="contributor",
        merged_pr_count=prs,
        push_count=pushes,
    )


def answers(client: APIClient, repo: Repository) -> list[bool]:
    """``contributed`` of the list item, the detail and the saved entry."""
    items = client.get(LIST).json()["results"]
    item = next(i for i in items if i["repository_id"] == repo.pk)
    detail = client.get(f"{LIST}/{item['id']}").json()
    (saved,) = client.get("/api/v1/saved").json()["results"]
    # The other projects of the list never get it.
    assert not any(i["contributed"] for i in items if i is not item)
    return [item["contributed"], detail["contributed"], saved["contributed"]]


@pytest.mark.parametrize(
    ("prs", "pushes", "expected"),
    [(4, 0, True), (0, 1, True), (None, 1, True), (0, 0, False), (None, None, False)],
)
def test_stored_contributions(
    signed_in_client: APIClient,
    user: User,
    repo: Repository,
    prs: int | None,
    pushes: int | None,
    expected: bool,
) -> None:
    contribute(user, repo, prs, pushes)
    assert answers(signed_in_client, repo) == [expected] * 3


def test_only_the_users_own_contributions(signed_in_client: APIClient, repo: Repository) -> None:
    contribute(UserFactory.create(), repo, 4, 2)
    assert answers(signed_in_client, repo) == [False] * 3


def test_saved_project_no_longer_recommended(
    signed_in_client: APIClient, user: User, repo: Repository
) -> None:
    contribute(user, repo, 1, 0)
    Recommendation.objects.filter(repository=repo).delete()
    (saved,) = signed_in_client.get("/api/v1/saved").json()["results"]
    assert saved["recommendation"] is None and saved["contributed"] is True


def test_order_and_labels_stay(signed_in_client: APIClient, user: User, repo: Repository) -> None:
    def order() -> list[Any]:
        items = signed_in_client.get(LIST).json()["results"]
        return [(i["repository_id"], i["match_label"]) for i in items]

    before = order()
    contribute(user, repo, 4, 0)
    generate(user)
    assert order() == before
