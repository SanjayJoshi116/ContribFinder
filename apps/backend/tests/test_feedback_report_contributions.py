"""report-merged-contributions: merged pull requests that followed positive feedback."""

import dataclasses
import json
from datetime import datetime, timedelta
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command
from django.utils import timezone

from accounts.models import User
from e2e.builders import make_candidate_repo
from feedback.models import RecommendationFeedback
from repositories.models import Repository, UserRepository
from services.evaluation.feedback_report import Event, build, load

from .factories import UserFactory

pytestmark = pytest.mark.django_db

V2 = "v2-deterministic"


def day(n: int) -> datetime:
    return timezone.now() - timedelta(days=100 - n)


@pytest.fixture
def repo() -> Repository:
    return make_candidate_repo(1, "secret-owner/secret-repo")


def feedback(
    user: User, repo: Repository, on: int, action: str = "opened_repository", version: str = V2
) -> None:
    event = RecommendationFeedback.objects.create(
        user=user,
        repository=repo,
        repository_full_name=repo.full_name,
        action=action,
        config_version=version,
        rank=1 if version else None,
        match_label="strong" if version else "",
    )
    RecommendationFeedback.objects.filter(pk=event.pk).update(created_at=day(on))


def contribution(
    user: User, repo: Repository, *, last: int, stored: int, prs: int = 1, pushes: int = 0
) -> None:
    link = UserRepository.objects.create(
        user=user,
        repository=repo,
        relation="contributor",
        merged_pr_count=prs,
        push_count=pushes,
        last_contributed_at=day(last),
    )
    UserRepository.objects.filter(pk=link.pk).update(linked_at=day(stored))


def counted() -> dict[str, int]:
    return {c.version: c.merged_contributions for c in build(load(None)).configs}


def test_after_opening_a_project(user: User, repo: Repository) -> None:
    feedback(user, repo, on=10)
    contribution(user, repo, last=17, stored=18)
    assert counted() == {V2: 1}


def test_already_a_contributor(user: User, repo: Repository) -> None:
    contribution(user, repo, last=20, stored=5)  # later syncs move only the last time
    feedback(user, repo, on=10, action="saved")
    assert counted() == {V2: 0}


def test_merged_before_and_stored_after(user: User, repo: Repository) -> None:
    feedback(user, repo, on=10, action="saved")
    contribution(user, repo, last=9, stored=18)
    assert counted() == {V2: 0}


def test_pushes_only(user: User, repo: Repository) -> None:
    feedback(user, repo, on=10)
    contribution(user, repo, last=17, stored=18, prs=0, pushes=3)
    assert counted() == {V2: 0}


def test_undone_save_and_dismissal(user: User, repo: Repository) -> None:
    feedback(user, repo, on=10, action="saved")
    feedback(user, repo, on=11, action="unsaved")
    feedback(user, repo, on=12, action="dismissed")
    contribution(user, repo, last=17, stored=18)
    assert counted() == {V2: 0}


def test_opened_again_afterwards_counts_once(user: User, repo: Repository) -> None:
    feedback(user, repo, on=9, action="saved")
    feedback(user, repo, on=10)
    contribution(user, repo, last=17, stored=18)
    feedback(user, repo, on=30)
    assert counted() == {V2: 1}


def test_another_users_contribution(user: User, repo: Repository) -> None:
    feedback(user, repo, on=10)
    contribution(UserFactory.create(), repo, last=17, stored=18)
    assert counted() == {V2: 0}


def test_a_renamed_project_and_an_event_without_a_version(user: User, repo: Repository) -> None:
    feedback(user, repo, on=10)
    feedback(user, repo, on=11, version="")
    Repository.objects.filter(pk=repo.pk).update(full_name="secret-owner/renamed", name="renamed")
    contribution(user, repo, last=17, stored=18)
    assert counted() == {V2: 1}


def test_shares_stay_the_same() -> None:
    events = [
        Event(n, "saved" if n % 3 else "dismissed", V2, n + 1, "strong", "", f"o/r{n}")
        for n in range(20)
    ]
    (without,) = build(events, minimum=1).configs
    (with_merges,) = build([e._replace(merged_after=True) for e in events], minimum=1).configs
    assert with_merges.merged_contributions == 13
    assert dataclasses.replace(with_merges, merged_contributions=0) == without


def test_command_gives_totals_only(user: User, repo: Repository, tmp_path: Path) -> None:
    feedback(user, repo, on=10)
    contribution(user, repo, last=17, stored=18)
    out, path = StringIO(), tmp_path / "report.json"
    call_command("feedback_report", "--json", str(path), stdout=out)
    assert "merged contributions: 1" in out.getvalue()
    assert "does not show that the feedback caused it" in out.getvalue()
    written = path.read_text(encoding="utf-8")
    assert json.loads(written)["configs"][0]["merged_contributions"] == 1
    assert "secret" not in written + out.getvalue()
