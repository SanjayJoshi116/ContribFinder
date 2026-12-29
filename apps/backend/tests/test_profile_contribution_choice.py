"""leave-out-contributions: contributed projects the user leaves out of the profile."""

from typing import Any, cast

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from developers.models import SkillEvidence
from repositories.models import Repository, UserRepository
from repositories.queries import contributed_by
from services.data_deletion import delete_github_data
from services.profiling.analysis import ProfileAnalysisService, build_input
from services.profiling.choice import NotChoosable, leave_out

from .factories import UserFactory
from .profile_data import add_repo
from .test_profile_repository_choice import analyses, left_out, pk

pytestmark = pytest.mark.django_db

LIST = "/api/v1/profile/contributions"
URL = f"{LIST}/excluded"
CONTRIBUTOR = UserRepository.Relation.CONTRIBUTOR


def put(client: APIClient, *ids: Any) -> Any:
    return client.put(URL, {"repository_ids": list(ids)}, format="json")


def test_a_left_out_project_is_no_evidence_and_comes_back(analyzed: User) -> None:
    assert SkillEvidence.objects.filter(repository__name="r3").exists()
    leave_out(analyzed, [pk("r3")], CONTRIBUTOR)
    assert build_input(analyzed, timezone.now()).contributions == ()
    after = ProfileAnalysisService(analyzed).run()
    assert not after.skills.filter(skill__slug="go").exists()
    # Still a fact about the user.
    link = UserRepository.objects.annotate(contributed=contributed_by(analyzed)).get(
        repository__name="r3"
    )
    assert cast(Any, link).contributed is True

    leave_out(analyzed, [], CONTRIBUTOR)
    assert ProfileAnalysisService(analyzed).run().skills.filter(skill__slug="go").exists()


def test_the_two_choices_do_not_change_each_other(analyzed: User) -> None:
    leave_out(analyzed, [pk("r1")])
    leave_out(analyzed, [pk("r3")], CONTRIBUTOR)
    assert left_out(analyzed) == {"r1", "r3"}
    leave_out(analyzed, [])
    assert left_out(analyzed) == {"r3"}


def test_a_later_sync_keeps_the_choice(analyzed: User) -> None:
    leave_out(analyzed, [pk("r3")], CONTRIBUTOR)
    # As the sync writes a contribution it finds again.
    UserRepository.objects.update_or_create(
        user=analyzed,
        repository_id=pk("r3"),
        relation=CONTRIBUTOR,
        defaults={"merged_pr_count": 9, "push_count": 1, "last_contributed_at": timezone.now()},
    )
    assert left_out(analyzed) == {"r3"}


def test_a_change_starts_one_analysis_and_the_same_choice_none(analyzed: User) -> None:
    leave_out(analyzed, [], CONTRIBUTOR)
    assert analyses(analyzed) == []
    leave_out(analyzed, [pk("r3")], CONTRIBUTOR)
    leave_out(analyzed, [pk("r3")], CONTRIBUTOR)
    assert [job.status for job in analyses(analyzed)] == ["PENDING"]


def test_own_foreign_and_fork_change_nothing(analyzed: User) -> None:
    add_repo(UserFactory(), 8, relation=CONTRIBUTOR)
    add_repo(analyzed, 9, relation=CONTRIBUTOR)
    Repository.objects.filter(name="r9").update(is_fork=True)
    for bad in (pk("r1"), pk("r8"), pk("r9"), -1):
        with pytest.raises(NotChoosable):
            leave_out(analyzed, [pk("r3"), bad], CONTRIBUTOR)
    assert (left_out(analyzed), analyses(analyzed)) == (set(), [])


def test_deleting_the_data_forgets_the_choice(analyzed: User) -> None:
    leave_out(analyzed, [pk("r3")], CONTRIBUTOR)
    delete_github_data(analyzed)
    assert not UserRepository.objects.filter(user=analyzed).exists()


def test_the_list_holds_only_the_users_contributions(
    signed_in_client: APIClient, analyzed: User
) -> None:
    add_repo(UserFactory(), 8, relation=CONTRIBUTOR)
    add_repo(analyzed, 9, relation=CONTRIBUTOR)
    Repository.objects.filter(name="r9").update(is_fork=True)
    assert put(signed_in_client, pk("r3")).json() == {"repository_ids": [pk("r3")]}
    [project] = signed_in_client.get(LIST).json()["results"]
    assert set(project) == {
        "id",
        "full_name",
        "html_url",
        "description",
        "merged_pr_count",
        "push_count",
        "last_contributed_at",
        "counts_for_profile",
    }
    assert (project["id"], project["counts_for_profile"]) == (pk("r3"), False)


def test_put_refuses_an_own_repository(signed_in_client: APIClient, analyzed: User) -> None:
    response = put(signed_in_client, pk("r1"))
    assert response.status_code == 400
    assert "repository_ids" in response.json()["error"]["details"]


def test_the_endpoints_need_a_session_and_a_csrf_token(
    analyzed: User, csrf_client: APIClient
) -> None:
    assert APIClient().get(LIST).status_code == 401
    assert put(APIClient()).status_code == 401
    csrf_client.force_login(analyzed)
    assert put(csrf_client, pk("r3")).status_code == 403
