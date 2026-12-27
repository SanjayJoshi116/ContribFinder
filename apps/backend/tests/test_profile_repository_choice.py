"""choose-profile-repositories: own repositories the user leaves out of the profile."""

from datetime import timedelta
from typing import Any, cast
from unittest.mock import patch

import pytest
import respx
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from developers.models import DeveloperProfile, DeveloperSkill, InterestEvidence, SkillEvidence
from developers.tasks import extract_developer_skills
from github.tasks import sync_github_profile
from jobs.models import SyncJob
from repositories.models import Repository, UserRepository
from repositories.tasks import generate_candidates
from services import jobs
from services.discovery.developer import owned_names
from services.discovery.service import DiscoveryService
from services.errors import PermanentJobError
from services.profiling.analysis import ProfileAnalysisService, build_input
from services.profiling.choice import NotOwnRepositories, leave_out

from .factories import UserFactory
from .profile_data import add_repo, synced  # noqa: F401  (fixture)
from .test_discovery_service import new_job as discovery_job
from .test_github_sync import mock_github, repo_json, run, running_sync_job

pytestmark = pytest.mark.django_db

URL = "/api/v1/profile/repositories/excluded"
ANALYSIS = SyncJob.JobType.PROFILE_ANALYSIS


def pk(name: str) -> int:
    return Repository.objects.get(name=name).pk


def left_out(user: User) -> set[str]:
    links = UserRepository.objects.filter(user=user, counts_for_profile=False)
    return set(links.values_list("repository__name", flat=True))


def analyses(user: User) -> list[SyncJob]:
    return list(SyncJob.objects.filter(user=user, job_type=ANALYSIS).order_by("pk"))


def put(client: APIClient, *ids: Any) -> Any:
    return client.put(URL, {"repository_ids": list(ids)}, format="json")


# --- profile ---------------------------------------------------------------------------------


def test_a_left_out_repository_is_no_evidence(synced) -> None:
    before = ProfileAnalysisService(synced).run()
    assert before.languages[0]["repo_count"] == 2
    leave_out(synced, [pk("r1")])
    after = ProfileAnalysisService(synced).run()

    skills = set(DeveloperSkill.objects.values_list("skill__slug", flat=True))
    assert "kubernetes" not in skills
    assert "python" in skills  # still from r2
    assert not SkillEvidence.objects.filter(repository__name="r1").exists()
    assert not InterestEvidence.objects.filter(repository__name="r1").exists()
    assert after.languages[0]["repo_count"] == 1
    assert "Django" in before.summary and "Django" not in after.summary  # now only in the README
    assert [repo.full_name for repo in build_input(synced, timezone.now()).owned] == [
        Repository.objects.get(name="r2").full_name
    ]

    leave_out(synced, [])
    ProfileAnalysisService(synced).run()
    assert SkillEvidence.objects.filter(repository__name="r1").exists()


def test_everything_may_be_left_out(synced) -> None:
    leave_out(synced, [pk("r1"), pk("r2")])
    profile = ProfileAnalysisService(synced).run()
    assert profile.languages == []
    assert profile.skills.filter(skill__slug="go").exists()  # the contribution still counts


def test_discovery_topics_leave_it_out_but_it_is_still_owned(synced) -> None:
    leave_out(synced, [pk("r1")])
    service = DiscoveryService(discovery_job(synced))
    service.profile = ProfileAnalysisService(synced).run()
    service.now = timezone.now()
    assert service._input().own_repository_topics == (("cli",),)
    assert Repository.objects.get(name="r1").full_name.lower() in owned_names(synced)


@respx.mock
def test_the_choice_survives_a_sync(user: User) -> None:
    mock_github(respx.mock, repos=[repo_json(1), repo_json(2)])
    run(running_sync_job(user))
    leave_out(user, [pk("r1")])
    SyncJob.objects.filter(user=user).update(status="COMPLETED")
    run(running_sync_job(user))
    assert left_out(user) == {"r1"}


# --- storing and jobs ------------------------------------------------------------------------


@pytest.fixture
def analyzed(synced) -> User:
    ProfileAnalysisService(synced).run()
    user: User = synced
    return user


def test_a_change_starts_one_analysis_and_the_same_choice_none(analyzed: User) -> None:
    ids = [pk("r1"), pk("r2")]
    assert leave_out(analyzed, ids) == sorted(ids)
    (job,) = analyses(analyzed)
    assert job.status == "PENDING"
    SyncJob.objects.filter(pk=job.pk).update(status="COMPLETED")
    leave_out(analyzed, ids[::-1])
    assert len(analyses(analyzed)) == 1


def test_foreign_contributed_fork_and_unknown_change_nothing(analyzed: User) -> None:
    add_repo(UserFactory(), 8)
    add_repo(analyzed, 9)
    Repository.objects.filter(name="r9").update(is_fork=True)
    for bad in (pk("r8"), pk("r3"), pk("r9"), 10**30, -1):
        with pytest.raises(NotOwnRepositories):
            leave_out(analyzed, [pk("r1"), bad])
    assert (left_out(analyzed), analyses(analyzed)) == (set(), [])


def test_without_a_profile_the_choice_waits_for_the_first_analysis(synced) -> None:
    leave_out(synced, [pk("r1")])
    assert (left_out(synced), analyses(synced)) == ({"r1"}, [])


def test_a_choice_during_an_analysis_runs_it_again(analyzed: User) -> None:
    real_run = ProfileAnalysisService.run

    def run_with_a_choice(self: ProfileAnalysisService) -> DeveloperProfile:
        leave_out(analyzed, [pk("r1")])
        return real_run(self)

    job, _ = jobs.start_profile_analysis(analyzed)
    with patch.object(ProfileAnalysisService, "run", run_with_a_choice):
        extract_developer_skills.delay(job.pk)
    first, second = analyses(analyzed)
    assert (first.status, second.status) == ("COMPLETED", "PENDING")
    # Discovery waits for the analysis that knows the choice.
    assert not SyncJob.objects.filter(job_type=jobs.DISCOVERY).exists()


def test_a_failed_analysis_is_run_again_when_asked(analyzed: User) -> None:
    def fail(self: ProfileAnalysisService) -> DeveloperProfile:
        leave_out(analyzed, [pk("r1")])
        raise PermanentJobError("analysis_failed", "x")

    job, _ = jobs.start_profile_analysis(analyzed)
    with patch.object(ProfileAnalysisService, "run", fail):
        extract_developer_skills.delay(job.pk)
    assert [j.status for j in analyses(analyzed)] == ["FAILED", "PENDING"]


def test_a_sync_that_has_yet_to_analyze_reads_the_choice(analyzed: User) -> None:
    sync = running_sync_job(analyzed)
    leave_out(analyzed, [pk("r1")])
    assert analyses(analyzed) == []

    SyncJob.objects.filter(pk=sync.pk).update(steps={**sync.steps, "analysis": "running"})
    leave_out(analyzed, [])
    assert len(analyses(analyzed)) == 1


@pytest.mark.parametrize("waiting", [True, False])
def test_a_choice_waiting_for_a_failed_sync_is_analyzed(analyzed: User, waiting: bool) -> None:
    def fail(job: SyncJob) -> None:
        if waiting:
            leave_out(analyzed, [pk("r1")])
        raise PermanentJobError("github_unavailable", "x")

    sync, _ = jobs.start_profile_sync(analyzed)
    with patch("github.tasks._run", fail):
        sync_github_profile.delay(sync.pk)
    sync.refresh_from_db()
    assert sync.status == "FAILED"
    assert len(analyses(analyzed)) == int(waiting)


@pytest.mark.parametrize("lost_by", ["recovery", "redelivery", "new sync"])
def test_a_choice_waiting_for_a_lost_sync_is_analyzed(
    analyzed: User, settings: Any, lost_by: str
) -> None:
    sync = running_sync_job(analyzed)
    leave_out(analyzed, [pk("r1")])
    assert analyses(analyzed) == []
    SyncJob.objects.filter(pk=sync.pk).update(
        attempts=settings.SYNC_MAX_ATTEMPTS, updated_at=timezone.now() - timedelta(days=1)
    )
    if lost_by == "recovery":
        assert jobs.recover_stale_jobs() == {"requeued": 0, "failed": 1}
    elif lost_by == "redelivery":
        assert jobs.claim_job(sync.pk) is None
    else:
        jobs.start_profile_sync(analyzed)
    sync.refresh_from_db()
    assert (sync.status, sync.error_code) == ("FAILED", "worker_lost")
    assert [job.status for job in analyses(analyzed)] == ["PENDING"]


@pytest.mark.parametrize("status", ["RUNNING", "RETRYING"])
def test_an_analysis_has_a_started_discovery_run_again(analyzed: User, status: str) -> None:
    discovery = jobs.new_job(analyzed, jobs.DISCOVERY)
    SyncJob.objects.filter(pk=discovery.pk).update(status=status)
    job, _ = jobs.start_profile_analysis(analyzed)
    extract_developer_skills.delay(job.pk)
    discovery.refresh_from_db()
    assert discovery.rerun_requested is True

    SyncJob.objects.filter(pk=discovery.pk).update(status="RETRYING")
    claimed = jobs.claim_job(discovery.pk)  # resumes its old plan, so the request stays
    assert claimed is not None and claimed.rerun_requested is True
    with patch("repositories.tasks.DiscoveryService") as service:
        SyncJob.objects.filter(pk=discovery.pk).update(status="RETRYING")
        generate_candidates.delay(discovery.pk)
    assert service.called
    runs = SyncJob.objects.filter(user=analyzed, job_type=jobs.DISCOVERY).order_by("pk")
    assert [run.status for run in runs] == ["COMPLETED", "PENDING"]
    assert not SyncJob.objects.filter(job_type=jobs.RECOMMENDATIONS).exists()


def test_a_sync_leaves_a_running_discovery_alone(analyzed: User) -> None:
    discovery = jobs.new_job(analyzed, jobs.DISCOVERY)
    SyncJob.objects.filter(pk=discovery.pk).update(status="RUNNING")
    jobs.start_discovery_after(running_sync_job(analyzed))
    discovery.refresh_from_db()
    assert discovery.rerun_requested is False


# --- API -------------------------------------------------------------------------------------


def test_put_stores_and_the_list_shows_it(signed_in_client: APIClient, analyzed: User) -> None:
    response = put(signed_in_client, pk("r1"), pk("r1"))
    assert (response.status_code, response.json()) == (200, {"repository_ids": [pk("r1")]})
    listed = signed_in_client.get("/api/v1/profile/repositories").json()["results"]
    assert {r["name"]: r["counts_for_profile"] for r in listed} == {"r1": False, "r2": True}


def test_the_list_shows_the_users_own_choice(signed_in_client: APIClient, analyzed: User) -> None:
    """Another user's link to the same repository never decides the mark."""
    UserRepository.objects.create(
        user=cast(User, UserFactory()), repository_id=pk("r1"), counts_for_profile=False
    )
    listed = signed_in_client.get("/api/v1/profile/repositories").json()["results"]
    assert [r["counts_for_profile"] for r in listed] == [True, True]


def test_the_status_shows_the_analysis(signed_in_client: APIClient, analyzed: User) -> None:
    put(signed_in_client, pk("r1"))
    [job] = analyses(analyzed)
    body = signed_in_client.get("/api/v1/sync/status").json()
    assert (body["analysis"]["id"], body["analysis"]["status"]) == (job.pk, "PENDING")


@pytest.mark.parametrize("body", [{}, {"repository_ids": None}, {"repository_ids": ["x"]}])
def test_put_refuses_a_malformed_set(
    signed_in_client: APIClient, analyzed: User, body: dict[str, Any]
) -> None:
    assert signed_in_client.put(URL, body, format="json").status_code == 400


def test_put_refuses_a_foreign_repository(signed_in_client: APIClient, analyzed: User) -> None:
    add_repo(UserFactory(), 8)
    response = put(signed_in_client, pk("r1"), pk("r8"))
    assert response.status_code == 400
    assert "repository_ids" in response.json()["error"]["details"]
    assert left_out(analyzed) == set()


def test_put_needs_a_session_and_a_csrf_token(analyzed: User) -> None:
    assert put(APIClient()).status_code == 401
    client = APIClient(enforce_csrf_checks=True)
    client.force_login(analyzed)
    assert put(client, pk("r1")).status_code == 403
    assert left_out(analyzed) == set()
