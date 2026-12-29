"""hide-skills-and-interests: single entries the user hides from the profile."""

from typing import Any, cast
from unittest.mock import patch

import pytest
from rest_framework.test import APIClient

from accounts.models import User
from developers.models import DeveloperProfile
from developers.tasks import extract_developer_skills
from jobs.models import SyncJob
from services import jobs
from services.discovery.developer import skill_signals
from services.matching.features import load_developer
from services.profiling.analysis import ProfileAnalysisService
from services.profiling.choice import UnknownEntry, hide

from .factories import UserFactory
from .profile_data import add_repo
from .test_github_sync import running_sync_job
from .test_profile_repository_choice import analyses

pytestmark = pytest.mark.django_db

URL = "/api/v1/profile/hidden"


def entries(user: User) -> tuple[set[str], set[str]]:
    profile = DeveloperProfile.objects.get(user=user)
    return (
        set(profile.skills.values_list("skill__slug", flat=True)),
        set(profile.interests.values_list("interest__slug", flat=True)),
    )


def put(client: APIClient, skills: Any = (), interests: Any = ()) -> Any:
    body = {"skills": list(skills), "interests": list(interests)}
    return client.put(URL, body, format="json")


def test_hidden_entries_are_left_out_everywhere_and_come_back(analyzed: User) -> None:
    before = entries(analyzed)
    assert "python" in before[0] and "developer-tooling" in before[1]
    hide(analyzed, ["python"], ["developer-tooling"])
    profile = ProfileAnalysisService(analyzed).run()

    assert entries(analyzed) == (before[0] - {"python"}, before[1] - {"developer-tooling"})
    assert "Python" not in profile.summary and "tooling" not in profile.summary
    assert "python" not in {s.slug for s in skill_signals(profile)}
    features = load_developer(profile)
    assert "python" not in features.skills and "developer-tooling" not in features.interests

    # Later data with more evidence changes nothing.
    add_repo(analyzed, 5)
    ProfileAnalysisService(analyzed).run()
    assert "python" not in entries(analyzed)[0]

    hide(analyzed, [], [])
    ProfileAnalysisService(analyzed).run()
    assert entries(analyzed) == before


def test_another_user_is_not_affected(analyzed: User) -> None:
    other = cast(User, UserFactory())
    add_repo(other, 6)
    hide(analyzed, ["python"], [])
    ProfileAnalysisService(other).run()
    assert "python" in entries(other)[0]


def test_a_change_starts_one_analysis_and_the_same_set_none(analyzed: User) -> None:
    hide(analyzed, [], [])
    assert analyses(analyzed) == []
    hide(analyzed, ["python", "django"], [])
    hide(analyzed, ["django", "python", "python"], [])
    assert [job.status for job in analyses(analyzed)] == ["PENDING"]


def test_hiding_during_an_analysis_runs_it_again(analyzed: User) -> None:
    real_run = ProfileAnalysisService.run

    def run_and_hide(self: ProfileAnalysisService) -> DeveloperProfile:
        profile = real_run(self)
        hide(analyzed, ["python"], [])
        return profile

    job, _ = jobs.start_profile_analysis(analyzed)
    with patch.object(ProfileAnalysisService, "run", run_and_hide):
        extract_developer_skills.delay(job.pk)
    assert [j.status for j in analyses(analyzed)] == ["COMPLETED", "PENDING"]


def test_a_sync_that_has_yet_to_analyze_reads_the_set(analyzed: User) -> None:
    running_sync_job(analyzed)
    hide(analyzed, ["python"], [])
    assert not SyncJob.objects.filter(job_type=SyncJob.JobType.PROFILE_ANALYSIS).exists()


def test_the_api_stores_and_names_the_set(signed_in_client: APIClient, analyzed: User) -> None:
    response = put(signed_in_client, ["python", "django"], ["developer-tooling"])
    assert (response.status_code, response.json()) == (
        200,
        {"skills": ["django", "python"], "interests": ["developer-tooling"]},
    )
    body = signed_in_client.get("/api/v1/profile").json()
    assert body["hidden_skills"] == [
        {"slug": "django", "name": "Django"},
        {"slug": "python", "name": "Python"},
    ]
    assert body["hidden_interests"] == [{"slug": "developer-tooling", "name": "Developer tooling"}]


def test_an_unknown_entry_changes_nothing(signed_in_client: APIClient, analyzed: User) -> None:
    assert put(signed_in_client, ["python", "nope"]).status_code == 400
    assert put(signed_in_client, [], ["python"]).status_code == 400
    assert signed_in_client.put(URL, {"skills": []}, format="json").status_code == 400
    with pytest.raises(UnknownEntry):
        hide(analyzed, ["nope"], [])
    assert DeveloperProfile.objects.get(user=analyzed).hidden_skills == []


def test_a_slug_that_left_the_catalog_is_ignored(
    signed_in_client: APIClient, analyzed: User
) -> None:
    DeveloperProfile.objects.filter(user=analyzed).update(hidden_skills=["gone", "python"])
    body = signed_in_client.get("/api/v1/profile").json()
    assert [entry["slug"] for entry in body["hidden_skills"]] == ["python"]


def test_without_a_profile_or_a_session(
    signed_in_client: APIClient, user: User, csrf_client: APIClient
) -> None:
    response = put(signed_in_client, ["python"])
    assert (response.status_code, response.json()["error"]["code"]) == (404, "not_analyzed")
    assert put(APIClient(), ["python"]).status_code == 401
    csrf_client.force_login(user)
    assert put(csrf_client, ["python"]).status_code == 403
