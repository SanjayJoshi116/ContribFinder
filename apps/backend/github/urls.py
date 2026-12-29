from django.urls import path

from developers.api import (
    HiddenEntriesView,
    InterestListView,
    LearningGoalsView,
    SkillListView,
)
from jobs.api import StartSyncView

from .api import (
    ContributionListView,
    ExcludedContributionsView,
    ExcludedRepositoriesView,
    GitHubDataView,
    GitHubProfileView,
    RepositoryListView,
)

urlpatterns = [
    path("sync", StartSyncView.as_view(), name="profile-sync"),
    path("github", GitHubProfileView.as_view(), name="profile-github"),
    path("github-data", GitHubDataView.as_view(), name="profile-github-data"),
    path("repositories", RepositoryListView.as_view(), name="profile-repositories"),
    path(
        "repositories/excluded",
        ExcludedRepositoriesView.as_view(),
        name="profile-repositories-excluded",
    ),
    path("contributions", ContributionListView.as_view(), name="profile-contributions"),
    path(
        "contributions/excluded",
        ExcludedContributionsView.as_view(),
        name="profile-contributions-excluded",
    ),
    path("goals", LearningGoalsView.as_view(), name="profile-goals"),
    path("hidden", HiddenEntriesView.as_view(), name="profile-hidden"),
    path("skills", SkillListView.as_view(), name="profile-skills"),
    path("interests", InterestListView.as_view(), name="profile-interests"),
]
