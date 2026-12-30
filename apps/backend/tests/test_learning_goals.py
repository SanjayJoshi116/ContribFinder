"""learning-goals: skills the user wants to learn (storage, API, reasons)."""

from typing import Any
from unittest.mock import patch

import pytest
from rest_framework.test import APIClient

from accounts.models import User
from core.checks import profiling_config_check
from developers.models import DeveloperProfile
from github.models import GitHubAccount
from jobs.models import SyncJob
from repositories.tasks import generate_candidates
from services import jobs
from services.data_deletion import delete_github_data
from services.errors import PermanentJobError
from services.matching.features import load_developer
from services.profiling.analysis import ProfileAnalysisService
from services.profiling.choice import UnknownEntry
from services.profiling.goals import set_goals
from services.profiling.taxonomy import SKILLS_BY_SLUG
from services.ranking.explain import TEMPLATES

URL = "/api/v1/profile/goals"


def started(user: User, job_type: str) -> list[SyncJob]:
    return list(SyncJob.objects.filter(user=user, job_type=job_type).order_by("pk"))


def put(client: APIClient, *skills: Any) -> Any:
    return client.put(URL, {"skills": list(skills)}, format="json")


# --- storing and jobs ------------------------------------------------------------------------


@pytest.mark.django_db
def test_a_goal_is_no_skill_and_survives_an_analysis(analyzed: User) -> None:
    before = DeveloperProfile.objects.get(user=analyzed)
    set_goals(analyzed, ["rust"])
    after = ProfileAnalysisService(analyzed).run()
    assert after.learning_goals == ["rust"]
    assert not after.skills.filter(skill__slug="rust").exists()
    assert (after.summary, after.experience_level) == (before.summary, before.experience_level)


@pytest.mark.django_db
def test_goals_are_loaded_with_the_configured_strength(analyzed: User, settings: Any) -> None:
    settings.LEARNING_GOAL_CONFIDENCE = 0.25
    profile = set_goals(analyzed, ["rust"])
    assert profile is not None
    assert load_developer(profile).goals == {"rust": 0.25}


@pytest.mark.django_db
def test_a_change_starts_one_discovery_and_the_same_list_none(analyzed: User) -> None:
    set_goals(analyzed, [])
    assert started(analyzed, jobs.DISCOVERY) == []
    set_goals(analyzed, ["rust", "go"])
    set_goals(analyzed, ["rust", "go", "rust"])
    assert [job.status for job in started(analyzed, jobs.DISCOVERY)] == ["PENDING"]
    assert started(analyzed, jobs.RECOMMENDATIONS) == []


@pytest.mark.django_db
def test_a_running_discovery_runs_again(analyzed: User) -> None:
    job = jobs.new_job(analyzed, jobs.DISCOVERY)
    SyncJob.objects.filter(pk=job.pk).update(status="RUNNING")
    set_goals(analyzed, ["rust"])
    job.refresh_from_db()
    assert job.rerun_requested is True


@pytest.mark.django_db
def test_a_failed_search_still_ranks_with_the_goals(analyzed: User) -> None:
    set_goals(analyzed, ["rust"])
    [discovery] = started(analyzed, jobs.DISCOVERY)
    with patch("repositories.tasks._discover", side_effect=PermanentJobError("x")):
        generate_candidates.delay(discovery.pk)
    discovery.refresh_from_db()
    assert discovery.status == "FAILED"
    assert [job.status for job in started(analyzed, jobs.RECOMMENDATIONS)] == ["PENDING"]


@pytest.mark.django_db
def test_without_an_account_only_the_ranking_runs(analyzed: User) -> None:
    GitHubAccount.objects.filter(user=analyzed).delete()
    set_goals(User.objects.get(pk=analyzed.pk), ["rust"])
    assert started(analyzed, jobs.DISCOVERY) == []
    assert len(started(analyzed, jobs.RECOMMENDATIONS)) == 1


@pytest.mark.django_db
def test_goals_are_deleted_with_the_data(analyzed: User) -> None:
    set_goals(analyzed, ["rust"])
    delete_github_data(analyzed)
    assert not DeveloperProfile.objects.filter(user=analyzed).exists()


def test_the_strength_is_checked(settings: Any) -> None:
    settings.LEARNING_GOAL_CONFIDENCE = 1.5
    assert [e.id for e in profiling_config_check(None)] == ["core.E013"]


# --- API -------------------------------------------------------------------------------------


@pytest.mark.django_db
def test_the_api_stores_and_names_goals(signed_in_client: APIClient, analyzed: User) -> None:
    response = put(signed_in_client, "rust", "go")
    assert (response.status_code, response.json()) == (200, {"skills": ["rust", "go"]})
    assert signed_in_client.get("/api/v1/profile").json()["learning_goals"] == [
        {"slug": "rust", "name": "Rust"},
        {"slug": "go", "name": "Go"},
    ]


@pytest.mark.django_db
def test_too_many_and_unknown_goals_change_nothing(
    signed_in_client: APIClient, analyzed: User
) -> None:
    set_goals(analyzed, ["rust"])
    assert put(signed_in_client, "rust", "go", "java", "ruby").status_code == 400
    assert put(signed_in_client, "nope").status_code == 400
    with pytest.raises(UnknownEntry):
        set_goals(analyzed, ["rust", "go", "java", "ruby"])
    assert DeveloperProfile.objects.get(user=analyzed).learning_goals == ["rust"]


@pytest.mark.django_db
def test_without_a_profile_or_a_session(
    signed_in_client: APIClient, user: User, csrf_client: APIClient
) -> None:
    response = put(signed_in_client, "rust")
    assert (response.status_code, response.json()["error"]["code"]) == (404, "not_analyzed")
    assert put(APIClient(), "rust").status_code == 401
    csrf_client.force_login(user)
    assert put(csrf_client, "rust").status_code == 403


@pytest.mark.django_db
def test_the_catalog(signed_in_client: APIClient) -> None:
    body = signed_in_client.get("/api/v1/skills").json()
    assert len(body) == len(SKILLS_BY_SLUG)
    assert {"slug": "rust", "name": "Rust", "category": "language"} in body
    assert APIClient().get("/api/v1/skills").status_code == 401


# --- reasons ---------------------------------------------------------------------------------


def item(name: str, *, goal: bool = False, **kw: Any) -> dict[str, Any]:
    base = {"slug": name.lower(), "name": name, "share": 0.8, "confidence": 0.8, "repo_count": 0}
    base |= kw
    return {**base, "goal": True} if goal else base


@pytest.mark.parametrize(
    ("kind", "items", "text"),
    [
        ("skill", [item("Rust", goal=True)], "Uses Rust, which you want to learn"),
        (
            "skill",
            [item("Rust", goal=True), item("Python")],
            "Shares Python with your profile; also uses Rust, which you want to learn",
        ),
        (
            "language",
            [item("Rust", goal=True)],
            "Written mainly in Rust, which you want to learn",
        ),
        (
            "language",
            [item("Python"), item("Rust", goal=True, share=0.2)],
            "Written mainly in Python, one of your strongest languages; also uses Rust, which "
            "you want to learn",
        ),
        ("framework", [item("Django", goal=True)], "Uses Django, which you want to learn"),
        (
            "framework",
            [item("Flask", repo_count=2), item("Django", goal=True)],
            "Uses Flask, which appears in 2 of your repositories; also uses Django, which you "
            "want to learn",
        ),
    ],
)
def test_reasons_name_goals_separately(kind: str, items: list[Any], text: str) -> None:
    assert TEMPLATES[kind](items) == text
