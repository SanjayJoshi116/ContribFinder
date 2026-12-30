"""Feedback events, save and dismiss: models, service and API (Phase 8a, groups 1-3)."""

from collections.abc import Callable
from datetime import timedelta
from typing import Any, cast

import pytest
from django.db import IntegrityError, connection, transaction
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from developers.models import DeveloperProfile
from e2e.builders import add_candidate, make_issue
from feedback.models import (
    DismissedRepository,
    FeedbackAction,
    RecommendationFeedback,
    SavedRepository,
)
from github.models import GitHubAccount
from issues.models import Issue
from jobs.models import SyncJob
from recommendations.models import KeywordSearch, KeywordSearchResult, Recommendation
from repositories.models import Repository
from services import feedback
from services.evaluation import feedback_report
from services.ranking.service import RecommendationService
from services.repositories import lifecycle

from .factories import GitHubAccountFactory
from .test_recommendation_generation import (  # noqa: F401 - pytest fixtures
    developer,
    generate,
    pool,
    ready_repo,
    running_job,
)

pytestmark = [pytest.mark.django_db, pytest.mark.respx(assert_all_called=False)]

RECS = "/api/v1/recommendations"


def while_ranking(monkeypatch: pytest.MonkeyPatch, action: Callable[[], object]) -> None:
    """``action`` happens during a generation: after it ranked, before it writes."""
    from services.ranking import service

    original = service.rank_stored

    def rank_then_act(*args, **kwargs):
        ranked = original(*args, **kwargs)
        action()
        return ranked

    monkeypatch.setattr(service, "rank_stored", rank_then_act)


@pytest.fixture
def recs(user, developer, pool):
    generate(user)
    return {
        name: Recommendation.objects.filter(repository=repo).first() for name, repo in pool.items()
    }


def events(user, action: str | None = None):
    qs = RecommendationFeedback.objects.filter(user=user)
    return qs.filter(action=action) if action else qs


def other_user() -> User:
    return cast(GitHubAccount, GitHubAccountFactory()).user


# --- Models ---------------------------------------------------------------------------


def test_save_and_dismissal_are_unique_per_user(user, recs) -> None:
    repo = recs["django"].repository
    SavedRepository.objects.create(user=user, repository=repo)
    DismissedRepository.objects.create(user=user, repository=repo)
    for model in (SavedRepository, DismissedRepository):
        with pytest.raises(IntegrityError), transaction.atomic():
            model.objects.create(user=user, repository=repo)


def test_feedback_survives_recommendation_and_repository_deletion(user, recs) -> None:
    rec = recs["django"]
    feedback.record(user, rec.pk, "viewed")
    rec.delete()
    event = events(user).get()
    assert event.recommendation is None
    assert (event.repository_full_name, event.match_label, event.rank) == (
        "encode/django-tool",
        "strong",
        1,
    )
    Repository.objects.filter(pk=event.repository_id).delete()
    event.refresh_from_db()
    assert event.repository is None
    assert event.config_version == "v2-deterministic"


def test_saves_dismissals_and_feedback_cascade_with_the_user(user, recs) -> None:
    feedback.save(user, recs["django"].pk)
    feedback.dismiss(user, recs["plain"].repository_id)
    user.delete()
    assert not SavedRepository.objects.exists()
    assert not DismissedRepository.objects.exists()
    assert not RecommendationFeedback.objects.exists()


# --- Service --------------------------------------------------------------------------


def test_view_recorded_once_within_the_window(user, recs, settings) -> None:
    rec = recs["django"]
    assert feedback.record(user, rec.pk, "viewed") is True
    assert feedback.record(user, rec.pk, "viewed") is False
    assert events(user, "viewed").count() == 1
    events(user).update(
        created_at=timezone.now() - timedelta(minutes=settings.FEEDBACK_VIEW_DEDUP_MINUTES + 1)
    )
    assert feedback.record(user, rec.pk, "viewed") is True
    assert events(user, "viewed").count() == 2


def test_other_actions_are_not_deduplicated(user, recs) -> None:
    feedback.record(user, recs["django"].pk, "opened_repository")
    feedback.record(user, recs["django"].pk, "opened_repository")
    assert events(user, "opened_repository").count() == 2


def test_save_is_idempotent_and_unsave_records_once(user, recs) -> None:
    rec = recs["django"]
    first = feedback.save(user, rec.pk)
    again = feedback.save(user, rec.pk)
    assert first.pk == again.pk and first.saved_at == again.saved_at
    assert events(user, "saved").count() == 1
    assert feedback.unsave(user, rec.repository_id) is True
    assert feedback.unsave(user, rec.repository_id) is False
    unsaved = events(user, "unsaved").get()
    assert (unsaved.recommendation_id, unsaved.match_label) == (rec.pk, "strong")


def test_dismiss_removes_recommendation_and_unsaves(user, recs) -> None:
    rec = recs["django"]
    feedback.save(user, rec.pk)
    feedback.dismiss(user, rec.repository_id)
    assert not Recommendation.objects.filter(pk=rec.pk).exists()
    assert not SavedRepository.objects.filter(user=user).exists()
    assert DismissedRepository.objects.filter(user=user, repository=rec.repository).exists()
    event = events(user, "dismissed").get()
    assert (event.recommendation, event.rank, event.repository_full_name) == (
        None,
        1,
        "encode/django-tool",
    )
    unsaved = events(user, "unsaved").get()  # the dismiss removed the save: recorded too
    assert (unsaved.repository_full_name, unsaved.rank) == ("encode/django-tool", 1)


def test_dismiss_of_unsaved_repository_records_no_unsave(user, recs) -> None:
    feedback.dismiss(user, recs["django"].repository_id)
    assert not events(user, "unsaved").exists()


def test_save_after_a_dismiss_is_refused(user, recs) -> None:
    stale = Recommendation.objects.get(pk=recs["django"].pk)  # a second tab's copy
    feedback.dismiss(user, recs["django"].repository_id)
    with pytest.raises(Recommendation.DoesNotExist):
        feedback.save(user, stale.pk)
    assert not SavedRepository.objects.filter(user=user).exists()
    assert not events(user, "saved").exists()


def test_save_of_a_dismissed_repository_is_refused(user, recs) -> None:
    rec = recs["django"]
    DismissedRepository.objects.create(user=user, repository=rec.repository)  # row still there
    with pytest.raises(Recommendation.DoesNotExist):
        feedback.save(user, rec.pk)
    assert not SavedRepository.objects.filter(user=user).exists()


def test_save_endpoint_racing_a_dismiss_is_404(
    signed_in_client: APIClient, user, recs, monkeypatch
) -> None:
    stale = Recommendation.objects.get(pk=recs["django"].pk)
    feedback.dismiss(user, recs["django"].repository_id)
    monkeypatch.setattr("feedback.api._own_repository_id", lambda request, pk: stale.repository_id)
    response = signed_in_client.post(f"{RECS}/{stale.pk}/save")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
    assert not SavedRepository.objects.filter(user=user).exists()


def test_dismissed_repository_absent_after_regeneration(user, recs, pool) -> None:
    feedback.dismiss(user, recs["django"].repository_id)
    generate(user)
    repos = list(Recommendation.objects.order_by("rank").values_list("repository_id", "rank"))
    assert pool["django"].pk not in [r for r, _ in repos]
    assert [rank for _, rank in repos] == list(range(1, len(repos) + 1))


def test_dismissal_during_a_run_is_honored(user, recs, pool, monkeypatch) -> None:
    from services.matching.features import load_candidates as real_load

    def load_then_dismiss(profile, **kwargs):
        candidates = real_load(profile, **kwargs)  # the run already loaded the repository
        DismissedRepository.objects.create(user=user, repository=pool["django"])
        return candidates

    monkeypatch.setattr("services.ranking.service.load_candidates", load_then_dismiss)
    Recommendation.objects.all().delete()
    job = running_job(user)
    RecommendationService(job).run()
    ranks = list(Recommendation.objects.order_by("rank").values_list("repository_id", "rank"))
    assert pool["django"].pk not in [r for r, _ in ranks]
    assert [rank for _, rank in ranks] == list(range(1, len(ranks) + 1))
    job.refresh_from_db()
    assert job.metadata["kept"] == len(ranks)


def test_restore_records_and_starts_a_generation(user, recs, pool, monkeypatch) -> None:
    queued: list[int] = []
    monkeypatch.setattr(
        "recommendations.tasks.generate_recommendations.delay", lambda pk: queued.append(pk)
    )
    feedback.dismiss(user, recs["django"].repository_id)
    assert feedback.restore(user, pool["django"].pk) is True
    assert not DismissedRepository.objects.exists()
    assert events(user, "undismissed").count() == 1
    assert (
        SyncJob.objects.filter(user=user, job_type="recommendation_generation")
        .exclude(status="COMPLETED")
        .exists()
    )
    assert feedback.restore(user, pool["django"].pk) is False


def test_restore_brings_the_save_back(user, recs, pool, monkeypatch) -> None:
    first = timezone.now() - timedelta(days=30)
    feedback.save(user, recs["plain"].pk)
    feedback.save(user, recs["django"].pk)
    SavedRepository.objects.filter(repository=pool["django"]).update(saved_at=first)
    feedback.dismiss(user, pool["django"].pk)
    restore_and_generate(user, pool["django"].pk, monkeypatch)
    saved = SavedRepository.objects.get(repository=pool["django"])
    assert saved.saved_at == first
    assert saved.match_label == "strong"  # compared by the generation
    assert [s.repository_id for s in SavedRepository.objects.all()] == [
        pool["plain"].pk,
        pool["django"].pk,
    ]
    assert feedback.restore(user, pool["django"].pk) is False
    assert SavedRepository.objects.count() == 2


def test_restore_of_a_project_that_was_not_saved(user, recs, pool, monkeypatch) -> None:
    feedback.dismiss(user, pool["django"].pk)
    restore_and_generate(user, pool["django"].pk, monkeypatch)
    assert not SavedRepository.objects.exists()
    assert not events(user, "saved").exists()


def test_a_save_that_came_back_counts_where_it_was_made(user, recs, pool, monkeypatch) -> None:
    def outcomes() -> list[tuple[str, int, int]]:
        found = feedback_report.build(feedback_report.load(None), minimum=1)
        return [(c.version, row.positive, row.decisive) for c in found.configs for row in c.buckets]

    feedback.save(user, recs["django"].pk)
    once = outcomes()
    assert once == [("v2-deterministic", 1, 1)]
    feedback.dismiss(user, pool["django"].pk)
    assert outcomes() == [("v2-deterministic", 0, 1)]
    restore_and_generate(user, pool["django"].pk, monkeypatch)
    assert outcomes() == once
    first, again = events(user, "saved").order_by("pk")
    assert (again.rank, again.match_label) == (first.rank, first.match_label) == (1, "strong")
    assert again.created_at > first.created_at and again.recommendation is None
    feedback.unsave(user, pool["django"].pk)
    assert outcomes() == [("v2-deterministic", 0, 0)]


def test_restored_project_is_not_marked_as_new(user, recs, pool, monkeypatch) -> None:
    feedback.dismiss(user, pool["django"].pk)
    restore_and_generate(user, pool["django"].pk, monkeypatch)
    assert Recommendation.objects.get(repository=pool["django"]).first_recommended_at is None
    # One that only left the list enters it again.
    Recommendation.objects.filter(repository=pool["plain"]).delete()
    generate(user)
    assert Recommendation.objects.get(repository=pool["plain"]).first_recommended_at is not None


def test_restore_during_a_generation(user, recs, pool, monkeypatch) -> None:
    monkeypatch.setattr("recommendations.tasks.generate_recommendations.delay", lambda pk: None)
    feedback.save(user, recs["django"].pk)
    feedback.dismiss(user, pool["django"].pk)
    with monkeypatch.context() as patch:
        while_ranking(patch, lambda: feedback.restore(user, pool["django"].pk))
        generate(user)
    # This run did not load it, so nothing is claimed; the one the restore asked for compares it.
    assert SavedRepository.objects.get().matched_at is None
    generate(user)
    assert SavedRepository.objects.get().match_label == "strong"


def test_restored_projects_cost_no_query_each(user, developer, recs, pool, monkeypatch) -> None:
    # Never hidden, so both generations update a recommendation as well as creating some.
    add_candidate(developer, ready_repo(4, "someone/untouched"), rank=4)
    generate(user)
    assert Recommendation.objects.filter(repository__full_name="someone/untouched").exists()

    def queries(names: tuple[str, ...]) -> int:
        for name in names:
            feedback.dismiss(user, pool[name].pk)
        for name in names:
            feedback.restore(user, pool[name].pk)
        SyncJob.objects.filter(user=user).exclude(status="COMPLETED").delete()
        with CaptureQueriesContext(connection) as found:
            generate(user)
        return len(found)

    monkeypatch.setattr("recommendations.tasks.generate_recommendations.delay", lambda pk: None)
    assert queries(("django",)) == queries(("django", "plain"))


def test_feedback_does_not_change_scores(user, recs) -> None:
    before = sorted(Recommendation.objects.values_list("repository_id", "score", "rank"))
    for _ in range(5):
        feedback.record(user, recs["plain"].pk, "opened_repository")
    feedback.record(user, recs["plain"].pk, "viewed")
    feedback.save(user, recs["plain"].pk)
    generate(user)
    after = sorted(Recommendation.objects.values_list("repository_id", "score", "rank"))
    assert after == before


def test_events_keep_the_signal_values(signed_in_client: APIClient, user, recs, pool) -> None:
    rec = recs["django"]
    then = dict(rec.signal_scores)
    assert then
    feedback.record(user, rec.pk, "viewed")
    feedback.record(user, rec.pk, "opened_repository")
    feedback.save(user, rec.pk)
    Recommendation.objects.filter(pk=rec.pk).update(signal_scores={"skill": 0.5})
    feedback.dismiss(user, pool["django"].pk)  # what it is now, and removes the row
    stored = dict(events(user).values_list("action", "signal_scores"))
    assert stored == {
        "viewed": then,
        "opened_repository": then,
        "saved": then,
        "dismissed": {"skill": 0.5},
        "unsaved": {"skill": 0.5},
    }
    assert not events(user).exclude(issue_contribution_type="", issue_difficulty="").exists()
    for path in (RECS, "/api/v1/saved", "/api/v1/dismissed"):
        assert "signal_scores" not in signed_in_client.get(path).content.decode()


def test_event_without_a_recommendation_has_no_signal_values(user, recs) -> None:
    feedback.save(user, recs["django"].pk)
    Recommendation.objects.all().delete()
    feedback.unsave(user, recs["django"].repository_id)
    assert events(user, "unsaved").get().signal_scores == {}


# --- API ------------------------------------------------------------------------------


def test_post_feedback(signed_in_client: APIClient, user, recs) -> None:
    rec = recs["django"]
    response = signed_in_client.post(
        f"{RECS}/{rec.pk}/feedback", {"action": "opened_repository"}, format="json"
    )
    assert response.status_code == 204
    assert events(user, "opened_repository").get().recommendation_id == rec.pk


@pytest.mark.parametrize("action", ["saved", "dismissed", "nope", ""])
def test_post_feedback_rejects_other_actions(signed_in_client: APIClient, user, recs, action):
    response = signed_in_client.post(
        f"{RECS}/{recs['django'].pk}/feedback", {"action": action}, format="json"
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"
    assert not events(user).exists()


@pytest.mark.parametrize(
    ("method", "suffix"),
    [("post", "feedback"), ("post", "save"), ("delete", "save"), ("post", "dismiss")],
)
def test_other_users_recommendation_is_404(
    api_client: APIClient, recs, method: str, suffix: str
) -> None:
    other = other_user()
    DeveloperProfile.objects.create(user=other, analyzed_at=timezone.now())
    api_client.force_login(other)
    response = getattr(api_client, method)(
        f"{RECS}/{recs['django'].pk}/{suffix}", {"action": "viewed"}, format="json"
    )
    assert response.status_code == 404
    assert not RecommendationFeedback.objects.exists()
    assert not SavedRepository.objects.exists() and not DismissedRepository.objects.exists()
    assert Recommendation.objects.filter(pk=recs["django"].pk).exists()


def test_save_and_unsave_endpoints_and_saved_flag(signed_in_client: APIClient, recs) -> None:
    rec = recs["django"]
    assert signed_in_client.post(f"{RECS}/{rec.pk}/save").json() == {"saved": True}
    assert signed_in_client.get(f"{RECS}/{rec.pk}").json()["saved"] is True
    flags = {r["id"]: r["saved"] for r in signed_in_client.get(RECS).json()["results"]}
    assert flags[rec.pk] is True and flags[recs["plain"].pk] is False
    assert signed_in_client.delete(f"{RECS}/{rec.pk}/save").json() == {"saved": False}
    assert signed_in_client.get(f"{RECS}/{rec.pk}").json()["saved"] is False


def test_saved_flag_is_per_user(api_client: APIClient, user, recs) -> None:
    other = other_user()
    SavedRepository.objects.create(user=other, repository=recs["django"].repository)
    api_client.force_login(user)
    assert api_client.get(f"{RECS}/{recs['django'].pk}").json()["saved"] is False


def test_dismiss_endpoint(signed_in_client: APIClient, recs) -> None:
    rec = recs["django"]
    assert signed_in_client.post(f"{RECS}/{rec.pk}/dismiss").status_code == 204
    ids = [r["id"] for r in signed_in_client.get(RECS).json()["results"]]
    assert rec.pk not in ids
    body = signed_in_client.get("/api/v1/dismissed").json()
    assert body["count"] == 1
    entry = body["results"][0]
    assert entry.keys() == {"repository_id", "repository", "dismissed_at", "reason"}
    assert entry["repository"]["full_name"] == "encode/django-tool"
    assert entry["reason"] is None


def test_dismiss_with_a_reason(signed_in_client: APIClient, user, recs) -> None:
    rec = recs["django"]
    response = signed_in_client.post(
        f"{RECS}/{rec.pk}/dismiss", {"reason": "inactive"}, format="json"
    )
    assert response.status_code == 204
    assert DismissedRepository.objects.get(user=user).reason == "inactive"
    event = events(user, "dismissed").get()
    assert (event.dismiss_reason, event.rank) == ("inactive", 1)
    entry = signed_in_client.get("/api/v1/dismissed").json()["results"][0]
    assert entry["reason"] == "inactive"


def test_dismiss_without_a_body_has_no_reason(signed_in_client: APIClient, user, recs) -> None:
    signed_in_client.post(f"{RECS}/{recs['django'].pk}/dismiss")
    assert DismissedRepository.objects.get(user=user).reason == ""
    assert [(e.action, e.dismiss_reason) for e in events(user)] == [("dismissed", "")]


@pytest.mark.parametrize("reason", ["boring", "", None, "Too big"])
def test_dismiss_rejects_an_unknown_reason(signed_in_client: APIClient, user, recs, reason) -> None:
    rec = recs["django"]
    response = signed_in_client.post(f"{RECS}/{rec.pk}/dismiss", {"reason": reason}, format="json")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"
    assert Recommendation.objects.filter(pk=rec.pk).exists()
    assert not DismissedRepository.objects.exists()
    assert not events(user).exists()


def restore_and_generate(user, repository_id: int, monkeypatch) -> None:
    """Restore, then regenerate here instead of in the job the restore started."""
    monkeypatch.setattr("recommendations.tasks.generate_recommendations.delay", lambda pk: None)
    feedback.restore(user, repository_id)
    SyncJob.objects.filter(user=user).exclude(status="COMPLETED").delete()
    generate(user)


def test_dismiss_reason_does_not_change_scores(user, recs, pool, monkeypatch) -> None:
    feedback.dismiss(user, recs["django"].repository_id, "not_my_stack")
    generate(user)
    with_reason = dict(Recommendation.objects.values_list("repository_id", "score"))
    assert pool["django"].pk not in with_reason
    restore_and_generate(user, pool["django"].pk, monkeypatch)
    feedback.dismiss(user, pool["django"].pk)
    generate(user)
    assert dict(Recommendation.objects.values_list("repository_id", "score")) == with_reason


def test_dismiss_again_after_restore_keeps_no_old_reason(user, recs, pool, monkeypatch) -> None:
    feedback.dismiss(user, recs["django"].repository_id, "too_big")
    restore_and_generate(user, pool["django"].pk, monkeypatch)
    feedback.dismiss(user, pool["django"].pk)
    assert DismissedRepository.objects.get(user=user).reason == ""
    reasons = list(
        events(user, "dismissed").order_by("pk").values_list("dismiss_reason", flat=True)
    )
    assert reasons == ["too_big", ""]


def test_reason_given_after_hiding(
    signed_in_client: APIClient, user, recs, pool, monkeypatch
) -> None:
    feedback.dismiss(user, pool["django"].pk)
    restore_and_generate(user, pool["django"].pk, monkeypatch)
    feedback.dismiss(user, pool["django"].pk)
    url = f"/api/v1/dismissed/{pool['django'].pk}"
    for reason in ("inactive", "too_big"):  # the second replaces the first
        response = signed_in_client.patch(url, {"reason": reason}, format="json")
        assert response.status_code == 204
        assert signed_in_client.get("/api/v1/dismissed").json()["results"][0]["reason"] == reason
        # Only the event of this dismissal, and no further one.
        assert list(
            events(user, "dismissed").order_by("pk").values_list("dismiss_reason", flat=True)
        ) == ["", reason]
    [config] = feedback_report.build(feedback_report.load(None)).configs
    assert config.dismiss_reasons == {"too_big": 1, "none": 1}


@pytest.mark.parametrize("body", [{}, {"reason": ""}, {"reason": None}, {"reason": "boring"}])
def test_reason_must_be_a_known_one(signed_in_client: APIClient, user, recs, body) -> None:
    feedback.dismiss(user, recs["django"].repository_id, "inactive")
    url = f"/api/v1/dismissed/{recs['django'].repository_id}"
    assert signed_in_client.patch(url, body, format="json").status_code == 400
    assert DismissedRepository.objects.get().reason == "inactive"
    assert events(user, "dismissed").get().dismiss_reason == "inactive"


def test_reason_only_for_an_own_hidden_project(signed_in_client: APIClient, recs) -> None:
    repo = recs["django"].repository
    theirs = DismissedRepository.objects.create(user=other_user(), repository=repo)
    for pk in (repo.pk, 999_999):
        response = signed_in_client.patch(
            f"/api/v1/dismissed/{pk}", {"reason": "too_big"}, format="json"
        )
        assert response.status_code == 404
    theirs.refresh_from_db()
    assert theirs.reason == ""
    assert not RecommendationFeedback.objects.exists()


def test_restore_endpoint(signed_in_client: APIClient, user, recs, monkeypatch) -> None:
    monkeypatch.setattr("recommendations.tasks.generate_recommendations.delay", lambda pk: None)
    rec = recs["django"]
    signed_in_client.post(f"{RECS}/{rec.pk}/dismiss")
    response = signed_in_client.delete(f"/api/v1/dismissed/{rec.repository_id}")
    assert response.status_code == 204
    assert signed_in_client.get("/api/v1/dismissed").json()["count"] == 0
    assert signed_in_client.delete(f"/api/v1/dismissed/{rec.repository_id}").status_code == 204


def test_saved_list(signed_in_client: APIClient, user, recs) -> None:
    feedback.save(user, recs["plain"].pk)
    feedback.save(user, recs["django"].pk)
    body = signed_in_client.get("/api/v1/saved").json()
    assert body["count"] == 2
    first = body["results"][0]
    assert first.keys() == {
        "repository_id",
        "repository",
        "saved_at",
        "activity_label",
        "recommendation",
        "not_recommended_reason",
        "match",
        "contributed",
    }
    assert first["repository"]["full_name"] == "encode/django-tool"  # most recent first
    assert first["activity_label"] == "recently_active"
    assert first["recommendation"]["id"] == recs["django"].pk
    assert first["recommendation"]["match_label"] == "strong"
    assert first["recommendation"]["reasons"]
    assert "score" not in first["recommendation"]


def test_latest_snapshot_is_the_only_one_loaded(
    signed_in_client: APIClient,
    user,
    developer,
    recs,
) -> None:
    from repositories.models import RepositorySnapshot
    from repositories.queries import latest_snapshot
    from services.matching.features import load_candidates

    repo = recs["django"].repository
    newest = RepositorySnapshot.objects.filter(repository=repo).get()
    for days in (3, 2, 1):  # older snapshots, labelled differently
        RepositorySnapshot.objects.create(
            repository=repo,
            captured_at=newest.captured_at - timedelta(days=days),
            stars=1,
            forks=0,
            open_issues=0,
            activity_label="low_activity",
            thresholds_version="x",
        )
    feedback.save(user, recs["django"].pk)
    assert signed_in_client.get("/api/v1/saved").json()["results"][0]["activity_label"] == (
        "recently_active"
    )
    detail = signed_in_client.get(f"{RECS}/{recs['django'].pk}").json()
    assert detail["activity_signals"]["commits_90d"] == newest.commits_90d
    [loaded] = [r for r in load_candidates(developer) if r.id == repo.pk]
    assert loaded.snapshot is not None and loaded.snapshot.activity_label == "recently_active"
    [prefetched] = Repository.objects.filter(pk=repo.pk).prefetch_related(latest_snapshot())
    latest = prefetched.latest_snapshots  # type: ignore[attr-defined]
    assert [s.pk for s in latest] == [newest.pk]  # one row, not four


def test_saved_list_keeps_no_longer_recommended(signed_in_client: APIClient, user, recs) -> None:
    feedback.save(user, recs["django"].pk)
    Repository.objects.filter(pk=recs["django"].repository_id).update(is_eligible=False)
    generate(user)
    assert not Recommendation.objects.filter(repository=recs["django"].repository).exists()
    entry = signed_in_client.get("/api/v1/saved").json()["results"][0]
    assert entry["repository"]["full_name"] == "encode/django-tool"
    assert entry["recommendation"] is None
    assert signed_in_client.delete(f"/api/v1/saved/{entry['repository_id']}").status_code == 204
    assert signed_in_client.get("/api/v1/saved").json()["count"] == 0
    assert events(user, "unsaved").get().recommendation is None


def saved_entry(client: APIClient) -> dict[str, Any]:
    [entry] = client.get("/api/v1/saved").json()["results"]
    return cast(dict[str, Any], entry)


def test_saved_project_outside_the_pool_keeps_its_match(
    signed_in_client: APIClient, user, recs, developer
) -> None:
    feedback.save(user, recs["django"].pk)
    developer.candidates.filter(repository=recs["django"].repository).delete()
    others = list(
        Recommendation.objects.exclude(pk=recs["django"].pk)
        .order_by("rank")
        .values_list("repository_id", "match_label", "score")
    )
    generate(user)

    # Compared, but never recommended by itself; the others are ranked as without it.
    assert (
        list(
            Recommendation.objects.order_by("rank").values_list(
                "repository_id", "match_label", "score"
            )
        )
        == others
    )
    entry = saved_entry(signed_in_client)
    assert (entry["recommendation"], entry["not_recommended_reason"]) == (None, "matches")
    assert entry["match"]["match_label"] == "strong"
    assert entry["match"]["reasons"][0].keys() == {"type", "text", "detail"}


def test_saved_project_below_the_last_recommendation(
    signed_in_client: APIClient, user, recs, settings
) -> None:
    feedback.save(user, recs["plain"].pk)
    settings.RECOMMENDATIONS_TOP_N = 1
    generate(user)
    entry = saved_entry(signed_in_client)
    assert entry["not_recommended_reason"] == "matches" and entry["match"]


def test_saved_project_that_no_longer_matches(
    signed_in_client: APIClient, user, recs, developer
) -> None:
    feedback.save(user, recs["plain"].pk)
    developer.skills.all().delete()
    developer.interests.all().delete()
    generate(user)
    entry = saved_entry(signed_in_client)
    assert (entry["not_recommended_reason"], entry["match"]) == ("no_match", None)


@pytest.mark.parametrize(
    ("code", "reason"),
    [
        ("archived", "archived"),
        ("fork", "fork"),
        ("inactive", "inactive"),
        ("no_license", "no_license"),
        ("not_code", "not_code"),
        ("repository_unavailable", "unavailable"),
        ("name_released", "unknown"),
    ],
)
def test_a_rule_comes_before_the_stored_match(
    signed_in_client: APIClient, user, recs, code: str, reason: str
) -> None:
    feedback.save(user, recs["django"].pk)
    generate(user)
    Recommendation.objects.all().delete()
    Repository.objects.filter(pk=recs["django"].repository_id).update(
        is_eligible=False, ineligible_reason=code
    )
    entry = saved_entry(signed_in_client)
    assert (entry["not_recommended_reason"], entry["match"]) == (reason, None)


def test_saved_project_never_compared_is_unknown(signed_in_client: APIClient, user, recs) -> None:
    feedback.save(user, recs["django"].pk)
    assert saved_entry(signed_in_client)["not_recommended_reason"] is None  # recommended
    Recommendation.objects.all().delete()
    assert saved_entry(signed_in_client)["not_recommended_reason"] == "unknown"


def test_saved_project_that_cannot_be_ranked_loses_its_match(user, recs, pool) -> None:
    feedback.save(user, recs["django"].pk)
    generate(user)
    assert SavedRepository.objects.get().matched_at is not None
    Repository.objects.filter(pk=pool["django"].pk).update(lifecycle="discovered")
    generate(user)
    row = SavedRepository.objects.get()
    assert (row.match_label, row.match_reasons, row.matched_at) == ("", [], None)


def test_projects_saved_during_a_generation(user, recs, pool, monkeypatch) -> None:
    """A candidate is compared all the same; what the run did not load stays as it was saved."""
    unknown = ready_repo(60, "found/elsewhere")

    def save_both() -> None:
        feedback.save(user, recs["django"].pk)
        SavedRepository.objects.get_or_create(
            user=user, repository=unknown, defaults={"match_label": "good"}
        )

    while_ranking(monkeypatch, save_both)
    generate(user)
    rows = {s.repository_id: s for s in SavedRepository.objects.all()}
    assert rows[pool["django"].pk].match_label == "strong"
    assert (rows[unknown.pk].match_label, rows[unknown.pk].matched_at) == ("good", None)


def test_project_unsaved_during_a_generation_stays_unsaved(user, recs, monkeypatch) -> None:
    feedback.save(user, recs["django"].pk)
    while_ranking(monkeypatch, lambda: feedback.unsave(user, recs["django"].repository_id))
    generate(user)
    assert not SavedRepository.objects.exists()


def test_cancelled_generation_changes_no_saved_entry(user, recs) -> None:
    from services import jobs
    from services.errors import JobCancelled

    feedback.save(user, recs["django"].pk)
    generate(user)
    before = SavedRepository.objects.values().get()
    job = running_job(user)
    jobs.cancel_active_syncs(user)
    with pytest.raises(JobCancelled):
        RecommendationService(job).run()
    assert SavedRepository.objects.values().get() == before


def with_issues(repo: Repository) -> list[Issue]:
    return [
        make_issue(
            repo,
            number,
            technologies=[{"slug": "python", "source": "title"}],
            contribution_type="bug_fix",
        )
        for number in (1, 2)
    ]


def test_issues_of_a_saved_project_outside_the_pool(
    signed_in_client: APIClient, user, recs, developer, pool
) -> None:
    with_issues(pool["django"])
    generate(user)
    feedback.save(user, Recommendation.objects.get(repository=pool["django"]).pk)
    recommended = saved_entry(signed_in_client)
    assert recommended["recommendation"]["relevant_issue_count"] == 2
    assert recommended["match"] is None  # its issues are on the project page

    developer.candidates.filter(repository=pool["django"]).delete()
    generate(user)
    stored = SavedRepository.objects.get().issue_ids
    assert len(stored) == 2
    first, second = (Issue.objects.get(pk=pk) for pk in stored)
    listed = saved_entry(signed_in_client)["match"]["issues"]
    assert [issue["number"] for issue in listed] == [first.number, second.number]
    assert listed[0] == {
        "number": first.number,
        "title": first.title,
        "contribution_type": "bug_fix",
        "url": first.html_url,
    }
    first.delete()  # closed: gone without a generation
    assert [i["number"] for i in saved_entry(signed_in_client)["match"]["issues"]] == [
        second.number
    ]
    Repository.objects.filter(pk=pool["django"].pk).update(
        is_eligible=False, ineligible_reason="archived"
    )
    assert saved_entry(signed_in_client)["match"] is None
    generate(user)  # no longer loaded, so nothing is known of it
    assert SavedRepository.objects.get().issue_ids == []


def test_issues_of_a_saved_project_below_the_last_recommendation(
    signed_in_client: APIClient, user, recs, pool, settings
) -> None:
    feedback.save(user, recs["plain"].pk)
    with_issues(pool["plain"])
    settings.RECOMMENDATIONS_TOP_N = 0
    generate(user)
    assert len(saved_entry(signed_in_client)["match"]["issues"]) == 2


def test_issues_of_saved_projects_cost_one_query(
    signed_in_client: APIClient, user, recs, developer, pool
) -> None:
    for name in ("django", "plain"):
        with_issues(pool[name])
        feedback.save(user, recs[name].pk)
    developer.candidates.all().delete()
    generate(user)

    def queries(size: int) -> int:
        with CaptureQueriesContext(connection) as found:
            body = signed_in_client.get(f"/api/v1/saved?page_size={size}").json()
        assert [len(entry["match"]["issues"]) for entry in body["results"]] == [2] * size
        return len(found)

    queries(1)  # warm up
    assert queries(1) == queries(2)


def test_saved_list_shows_only_own_saves(api_client: APIClient, user, recs) -> None:
    SavedRepository.objects.create(user=other_user(), repository=recs["django"].repository)
    api_client.force_login(user)
    assert api_client.get("/api/v1/saved").json()["count"] == 0


def test_list_query_count_is_constant(signed_in_client: APIClient, user, recs, pool) -> None:
    signed_in_client.get(RECS)  # warm up session and content types
    with CaptureQueriesContext(connection) as few:
        signed_in_client.get(RECS)
    feedback.save(user, recs["django"].pk)
    extra = ready_repo(50, "extra/django-app", topics=("django",), deps=("django",))
    add_candidate(recs["django"].developer, extra)
    generate(user)
    feedback.save(user, Recommendation.objects.get(repository=extra).pk)
    with CaptureQueriesContext(connection) as more:
        signed_in_client.get(RECS)
    assert len(more) == len(few)


def test_saved_list_query_count_is_constant(signed_in_client: APIClient, user, recs) -> None:
    feedback.save(user, recs["django"].pk)
    signed_in_client.get("/api/v1/saved")
    with CaptureQueriesContext(connection) as one:
        signed_in_client.get("/api/v1/saved")
    feedback.save(user, recs["plain"].pk)
    with CaptureQueriesContext(connection) as two:
        signed_in_client.get("/api/v1/saved")
    assert len(two) == len(one)


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", "{recs}/{pk}/feedback"),
        ("post", "{recs}/{pk}/save"),
        ("delete", "{recs}/{pk}/save"),
        ("post", "{recs}/{pk}/dismiss"),
        ("delete", "/api/v1/saved/{repo}"),
        ("delete", "/api/v1/dismissed/{repo}"),
        ("patch", "/api/v1/dismissed/{repo}"),
    ],
)
def test_writes_require_csrf(user, recs, method: str, path: str) -> None:
    client = Client(enforce_csrf_checks=True)
    client.force_login(user)
    rec = recs["django"]
    url = path.format(recs=RECS, pk=rec.pk, repo=rec.repository_id)
    response = getattr(client, method)(url, {"action": "viewed"}, content_type="application/json")
    assert response.status_code == 403


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", f"{RECS}/1/feedback"),
        ("post", f"{RECS}/1/save"),
        ("post", f"{RECS}/1/dismiss"),
        ("get", "/api/v1/saved"),
        ("delete", "/api/v1/saved/1"),
        ("get", "/api/v1/dismissed"),
        ("delete", "/api/v1/dismissed/1"),
        ("patch", "/api/v1/dismissed/1"),
    ],
)
def test_signed_out_is_401(api_client: APIClient, method: str, path: str) -> None:
    assert getattr(api_client, method)(path).status_code == 401


def test_every_reader_shows_the_activity_generation_scored(
    signed_in_client: APIClient, user, developer, pool
) -> None:
    """CR5-2: a snapshot captured 40 days ago, pushed that day, never refreshed: the
    recommendation, its detail facts, the saved list and the discovery list agree."""
    from repositories.models import RepositorySnapshot

    repo = pool["django"]
    then = timezone.now() - timedelta(days=40)
    Repository.objects.filter(pk=repo.pk).update(pushed_at=then)
    RepositorySnapshot.objects.filter(repository=repo).update(captured_at=then, days_since_push=0)
    generate(user)
    rec = Recommendation.objects.get(repository=repo)
    assert rec.activity_label == "moderately_active"
    detail = signed_in_client.get(f"{RECS}/{rec.pk}").json()
    assert detail["activity_signals"]["days_since_push"] == 40
    feedback.save(user, rec.pk)
    saved = signed_in_client.get("/api/v1/saved").json()["results"][0]
    assert saved["activity_label"] == "moderately_active"
    pool_list = signed_in_client.get("/api/v1/discovery/candidates").json()["results"]
    [listed] = [c for c in pool_list if c["repository"]["full_name"] == repo.full_name]
    assert listed["activity_label"] == "moderately_active"
    assert RepositorySnapshot.objects.get(repository=repo).activity_label == "recently_active"


def test_services_never_read_another_users_recommendation(user, recs) -> None:
    """CR9-2: the services filter by user themselves, not only the views' ownership check."""
    stranger = other_user()
    rec = recs["django"]
    assert feedback.record(stranger, rec.pk, FeedbackAction.OPENED_REPOSITORY) is False
    with pytest.raises(Recommendation.DoesNotExist):
        feedback.save(stranger, rec.pk)
    assert not events(stranger).exists()
    assert not SavedRepository.objects.filter(user=stranger).exists()


# --- Search results -------------------------------------------------------------------------

REASONS = [{"type": "skill", "text": "Shares Python with your profile", "detail": {}}]


def search_result(user: User, repo: Repository) -> KeywordSearchResult:
    """``repo`` as the one result of the user's latest search."""
    KeywordSearch.objects.filter(developer__user=user).delete()
    search = KeywordSearch.objects.create(
        developer=DeveloperProfile.objects.get(user=user),
        job=SyncJob.objects.create(user=user, job_type="keyword_search", status="COMPLETED"),
        keyword="tool",
        started_at=timezone.now(),
    )
    return KeywordSearchResult.objects.create(
        search=search, repository=repo, position=1, match_label="good", reasons=REASONS
    )


@pytest.fixture
def found(user, recs) -> KeywordSearchResult:
    return search_result(user, ready_repo(70, "found/tool"))


def test_save_a_search_result(signed_in_client: APIClient, user, found, developer) -> None:
    url = f"/api/v1/saved/{found.repository_id}"
    before = list(Recommendation.objects.order_by("rank").values_list("pk", flat=True))
    assert signed_in_client.post(url).json() == {"saved": True}
    row = SavedRepository.objects.get()
    assert (row.match_label, row.match_reasons) == ("good", REASONS)
    assert row.matched_at == found.search.started_at
    event = events(user, "saved").get()
    assert (event.recommendation, event.rank, event.match_label, event.config_version) == (
        None,
        None,
        "",
        "",
    )
    assert signed_in_client.post(url).status_code == 200  # idempotent
    assert events(user, "saved").count() == 1
    assert not developer.candidates.filter(repository=found.repository).exists()
    assert list(Recommendation.objects.order_by("rank").values_list("pk", flat=True)) == before

    search_result(user, ready_repo(71, "found/other"))  # another search
    assert saved_entry(signed_in_client)["match"]["match_label"] == "good"


def test_saved_search_result_keeps_its_issues(signed_in_client: APIClient, user, found) -> None:
    ids = [issue.pk for issue in with_issues(found.repository)]
    KeywordSearchResult.objects.update(issue_ids=ids)
    feedback.save_result(user, found.repository_id)
    issues = saved_entry(signed_in_client)["match"]["issues"]
    assert [issue["number"] for issue in issues] == [1, 2]


def test_hide_a_search_result(signed_in_client: APIClient, user, found, developer) -> None:
    feedback.save_result(user, found.repository_id)
    url = f"/api/v1/dismissed/{found.repository_id}"
    assert signed_in_client.post(url, {"reason": "nope"}, format="json").status_code == 400
    assert not DismissedRepository.objects.exists()
    assert signed_in_client.post(url, {"reason": "too_big"}, format="json").status_code == 204
    assert DismissedRepository.objects.get().reason == "too_big"
    assert not SavedRepository.objects.exists()
    assert signed_in_client.post(f"/api/v1/saved/{found.repository_id}").status_code == 404
    assert signed_in_client.get("/api/v1/keyword-search").json()["results"] == []

    add_candidate(developer, found.repository)
    generate(user)
    assert not Recommendation.objects.filter(repository=found.repository).exists()


def test_restored_search_result_is_saved_again(user, found, monkeypatch) -> None:
    monkeypatch.setattr("recommendations.tasks.generate_recommendations.delay", lambda pk: None)
    first = feedback.save_result(user, found.repository_id).saved_at
    feedback.dismiss_result(user, found.repository_id)
    feedback.restore(user, found.repository_id)
    assert SavedRepository.objects.get().saved_at == first
    assert [e.config_version for e in events(user, "saved")] == ["", ""]


def test_hidden_result_that_is_also_recommended(user, recs) -> None:
    """It leaves the recommendations, and no event claims a place in them."""
    repo = recs["django"].repository
    search_result(user, repo)
    feedback.save_result(user, repo.pk)
    feedback.dismiss_result(user, repo.pk)
    assert not Recommendation.objects.filter(repository=repo).exists()
    found = events(user).values_list("action", "recommendation", "rank", "config_version")
    assert set(found) == {(a, None, None, "") for a in ("saved", "dismissed", "unsaved")}


@pytest.mark.parametrize("path", ["saved", "dismissed"])
def test_only_own_latest_results(signed_in_client: APIClient, user, found, path: str) -> None:
    def status(repository_id: int) -> int:
        response = signed_in_client.post(f"/api/v1/{path}/{repository_id}")
        return response.status_code

    stranger = other_user()
    DeveloperProfile.objects.create(user=stranger, analyzed_at=timezone.now())
    theirs = search_result(stranger, ready_repo(72, "found/theirs"))
    replaced = found.repository_id
    search_result(user, ready_repo(73, "found/newer"))
    recommended = Recommendation.objects.filter(developer__user=user).first()
    assert recommended is not None
    for repository_id in (theirs.repository_id, replaced, recommended.repository_id, 999_999):
        assert status(repository_id) == 404
    assert not events(user).exists()
    assert not SavedRepository.objects.exists() and not DismissedRepository.objects.exists()


@pytest.mark.parametrize("path", ["saved", "dismissed"])
def test_result_actions_need_a_session_and_a_token(user, found, path: str) -> None:
    url = f"/api/v1/{path}/{found.repository_id}"
    client = Client(enforce_csrf_checks=True)
    assert client.post(url).status_code in (401, 403)
    assert APIClient().post(url).status_code == 401
    client.force_login(user)
    assert client.post(url).status_code == 403
    assert not events(user).exists()


def test_result_saved_during_a_generation_keeps_its_match(user, found, monkeypatch) -> None:
    while_ranking(monkeypatch, lambda: feedback.save_result(user, found.repository_id))
    generate(user)
    assert SavedRepository.objects.get().match_label == "good"


def test_a_released_name_is_shown_without_its_link(
    signed_in_client: APIClient, user, recs, pool
) -> None:
    """The stored address opens the repository that has the name now."""
    names = [pool["django"].full_name, pool["plain"].full_name]
    feedback.save(user, recs["django"].pk)
    feedback.dismiss(user, pool["plain"].pk)
    urls = [f"/api/v1/{path}" for path in ("saved", "dismissed")]

    def shown() -> list[tuple[str, str | None]]:
        entries = [signed_in_client.get(url).json()["results"][0]["repository"] for url in urls]
        return [(entry["full_name"], entry["html_url"]) for entry in entries]

    assert shown() == [(names[0], pool["django"].html_url), (names[1], pool["plain"].html_url)]
    for name in names:
        lifecycle.release_name(name, 999)
    assert shown() == [(names[0], None), (names[1], None)]
