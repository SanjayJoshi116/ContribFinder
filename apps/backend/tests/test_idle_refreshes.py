"""The periodic refresh leaves out pools of users who cannot open the app (change
idle-repository-refreshes)."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
from django.utils import timezone

from accounts.models import User
from developers.models import DeveloperProfile
from e2e.builders import add_candidate, fresh_repo, make_candidate_repo
from feedback.models import DismissedRepository, SavedRepository
from repositories import tasks
from services.repositories import backlog

from .factories import UserFactory
from .repo_fixtures import expire_parts, take_name
from .shared_fixtures import developer, make_developer, signed_in_ago  # noqa: F401

pytestmark = pytest.mark.django_db


def picked() -> list[int]:
    return [pk for pk, _ in backlog.queue_batch(timezone.now())]


@pytest.mark.parametrize(
    "fields",
    [
        {"lifecycle": "stale"},
        {"lifecycle": "discovered", "lifecycle_changed_at": timezone.now() - timedelta(days=1)},
        {"lifecycle": "failed", "lifecycle_changed_at": timezone.now() - timedelta(days=9)},
    ],
    ids=["stale", "discovered", "failed"],
)
def test_only_users_who_can_have_a_session_are_covered(
    developer: DeveloperProfile, settings: Any, fields: dict[str, Any]
) -> None:
    settings.SESSION_COOKIE_AGE = 1000
    repo = make_candidate_repo(1, **fields)
    add_candidate(developer, repo)

    for idle in (1001, None):
        signed_in_ago(developer.user, idle)
        assert picked() == []
    repo.refresh_from_db()
    assert (repo.lifecycle, repo.refresh_queued_at) == (fields["lifecycle"], None)

    signed_in_ago(developer.user, 900)  # signed in again
    assert picked() == [repo.pk]


def test_the_age_limit_itself_is_covered(developer: DeveloperProfile, settings: Any) -> None:
    settings.SESSION_COOKIE_AGE = 1000
    now = timezone.now()
    repo = make_candidate_repo(1, lifecycle="stale")
    add_candidate(developer, repo)
    limit = now - timedelta(seconds=1000)
    User.objects.filter(pk=developer.user.pk).update(last_login=limit - timedelta(microseconds=1))
    assert backlog.queue_batch(now) == []
    User.objects.filter(pk=developer.user.pk).update(last_login=limit)
    assert [pk for pk, _ in backlog.queue_batch(now)] == [repo.pk]


def test_deactivated_developer(developer: DeveloperProfile) -> None:
    add_candidate(developer, make_candidate_repo(1, lifecycle="stale"))
    User.objects.filter(pk=developer.user.pk).update(is_active=False)
    assert picked() == []


def test_repository_shared_with_an_active_developer(developer: DeveloperProfile) -> None:
    signed_in_ago(developer.user, None)
    shared = make_candidate_repo(1, lifecycle="stale")
    add_candidate(developer, shared)
    add_candidate(make_developer(UserFactory(), "active"), shared)
    assert picked() == [shared.pk]


def test_idle_pool_is_still_marked_stale(developer: DeveloperProfile) -> None:
    signed_in_ago(developer.user, None)
    repo = fresh_repo(1)
    expire_parts(repo, ["readme"])
    add_candidate(developer, repo)
    assert backlog.mark_stale(timezone.now()) == 1
    assert picked() == []


def test_saved_repository_outside_every_pool(developer: DeveloperProfile) -> None:
    repo, orphan = fresh_repo(1), fresh_repo(2, "org/orphan")
    for each in (repo, orphan):
        expire_parts(each, ["activity"])
    SavedRepository.objects.create(user=developer.user, repository=repo)
    assert backlog.mark_stale(timezone.now()) == 1
    signed_in_ago(developer.user, None)
    assert picked() == []
    signed_in_ago(developer.user, 60)
    assert picked() == [repo.pk]


def test_dismissed_repository_waits_until_it_is_restored(developer: DeveloperProfile) -> None:
    repo = fresh_repo(1)
    expire_parts(repo, ["activity"])
    add_candidate(developer, repo)
    dismissal = DismissedRepository.objects.create(user=developer.user, repository=repo)
    assert backlog.mark_stale(timezone.now()) == 1
    assert picked() == []
    dismissal.delete()
    assert picked() == [repo.pk]


def test_dismissed_by_one_of_two_developers(developer: DeveloperProfile) -> None:
    repo = make_candidate_repo(1, lifecycle="stale")
    add_candidate(developer, repo)
    add_candidate(make_developer(UserFactory(), "active"), repo)
    DismissedRepository.objects.create(user=developer.user, repository=repo)
    assert picked() == [repo.pk]


def test_abandoned_analysis_is_recovered_for_an_idle_developer(
    developer: DeveloperProfile,
) -> None:
    signed_in_ago(developer.user, None)
    abandoned = make_candidate_repo(
        1, lifecycle="fetching", claimed_at=timezone.now() - timedelta(hours=1)
    )
    add_candidate(developer, abandoned)
    assert picked() == [abandoned.pk]


def test_released_name_is_refreshed_for_an_idle_developer(
    developer: DeveloperProfile,
    settings: Any,
    monkeypatch: pytest.MonkeyPatch,
    django_capture_on_commit_callbacks: Any,
) -> None:
    settings.CELERY_TASK_ALWAYS_EAGER = False
    sent: list[int] = []
    monkeypatch.setattr(tasks.sync_repository, "delay", sent.append)
    signed_in_ago(developer.user, None)
    holder = fresh_repo(1, "org/tool")
    add_candidate(developer, holder)
    with django_capture_on_commit_callbacks(execute=True):
        take_name()
    assert sent == [holder.pk]
