from django.conf import settings
from django.db.models import F, QuerySet
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.generics import ListAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.authentication import current_user
from core.serializers import error_responses
from repositories.models import Repository
from repositories.queries import owned_by
from services import accounts
from services.profiling.choice import NotOwnRepositories, leave_out

from .models import GitHubProfile
from .serializers import (
    ExcludedRepositoriesSerializer,
    GitHubProfileSerializer,
    RepositorySerializer,
)


class NotSynced(NotFound):
    default_code = "not_synced"
    default_detail = "Your GitHub data has not been synced yet."


class GitHubProfileView(APIView):
    """Stored data only: never calls GitHub."""

    @extend_schema(
        operation_id="profile_github",
        responses={200: GitHubProfileSerializer, **error_responses(401, 404)},
    )
    def get(self, request: Request) -> Response:
        profile = GitHubProfile.objects.filter(user=current_user(request)).first()
        if profile is None:
            raise NotSynced()
        return Response(GitHubProfileSerializer(profile).data)


class GitHubDataView(APIView):
    @extend_schema(
        operation_id="profile_github_data_delete",
        responses={
            204: OpenApiResponse(description="GitHub-derived data deleted."),
            **error_responses(401, 403),
        },
    )
    def delete(self, request: Request) -> Response:
        """Delete everything derived from GitHub; the account and connection stay."""
        accounts.delete_github_data(current_user(request), request)
        return Response(status=204)


class RepositoryPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"

    @property
    def max_page_size(self) -> int:  # type: ignore[override]
        """The per-sync repository cap (never below 100), so one request can return every
        synced repository. Read per request, so a changed setting applies at once."""
        cap: int = settings.GITHUB_SYNC_MAX_REPOS
        return max(100, cap)


class RepositoryListView(ListAPIView[Repository]):
    """Repositories the user owns, most recently pushed first. Stored data only. Repositories
    they only contributed to are profile evidence and are not listed here."""

    serializer_class = RepositorySerializer
    pagination_class = RepositoryPagination
    filter_backends = []

    def get_queryset(self) -> QuerySet[Repository]:
        return (
            owned_by(current_user(self.request))
            .annotate(counts_for_profile=F("user_links__counts_for_profile"))
            .prefetch_related("languages", "topics")
            .order_by(F("pushed_at").desc(nulls_last=True), "full_name")
        )

    @extend_schema(
        operation_id="profile_repositories",
        responses={200: RepositorySerializer(many=True), **error_responses(401)},
    )
    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        return super().get(request, *args, **kwargs)


class ExcludedRepositoriesView(APIView):
    @extend_schema(
        operation_id="profile_repositories_exclude",
        request=ExcludedRepositoriesSerializer,
        responses={200: ExcludedRepositoriesSerializer, **error_responses(400, 401, 403)},
    )
    def put(self, request: Request) -> Response:
        """Replace the set of own repositories left out of the profile. A changed set starts
        an analysis of the stored data in the background."""
        body = ExcludedRepositoriesSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        try:
            stored = leave_out(current_user(request), body.validated_data["repository_ids"])
        except NotOwnRepositories:
            raise ValidationError(
                {"repository_ids": "Only your own repositories that are not forks."}
            ) from None
        return Response(ExcludedRepositoriesSerializer({"repository_ids": stored}).data)
