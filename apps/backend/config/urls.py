from django.contrib import admin
from django.urls import URLPattern, URLResolver, include, path

from developers.api import DeveloperProfileView, SkillCatalogView
from issues.api import IssueListView
from recommendations.api import RecommendationListView
from recommendations.search_api import KeywordSearchView

api_v1: list[URLPattern | URLResolver] = [
    path("", include("core.urls")),
    path("auth/", include("accounts.urls")),
    path("profile", DeveloperProfileView.as_view(), name="profile"),
    path("skills", SkillCatalogView.as_view(), name="skill-catalog"),
    path("profile/", include("github.urls")),
    path("sync/", include("jobs.urls")),
    path("discovery/", include("repositories.urls")),
    path("recommendations", RecommendationListView.as_view(), name="recommendations"),
    path("recommendations/", include("recommendations.urls")),
    path("keyword-search", KeywordSearchView.as_view(), name="keyword-search"),
    path("", include("feedback.urls")),
    path("issues", IssueListView.as_view(), name="issues"),
    path("issues/", include("issues.urls")),
]

urlpatterns = [
    path("api/v1/", include(api_v1)),
    path("admin/", admin.site.urls),
]

handler400 = "core.views.bad_request"
handler403 = "core.views.permission_denied"
handler404 = "core.views.not_found"
handler500 = "core.views.server_error"
