"""Issue list (spec: issue-list) and detail (spec: issue-matching). Only issues relevant to one of
the requesting user's recommendations are visible; anything else is 404."""

from typing import Any

from django.db.models import QuerySet
from django_filters import rest_framework as filters
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import NotFound
from rest_framework.generics import ListAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.authentication import current_user
from core.pagination import ListPagination
from core.serializers import error_responses
from developers.models import DeveloperSkill
from services.issues.labels import INVITING
from services.profiling.taxonomy import MARKUP, SKILLS_BY_SLUG

from .models import KNOWN_CONTRIBUTION_TYPES, RecommendedIssue
from .serializers import IssueDetailSerializer, IssueListItemSerializer


# django-filter ships no type information.
class IssueFilter(filters.FilterSet):  # type: ignore[misc]
    contribution_type = filters.ChoiceFilter(
        choices=KNOWN_CONTRIBUTION_TYPES,
        field_name="issue__contribution_type",
    )
    label = filters.ChoiceFilter(
        choices=[(label, label) for label in INVITING],
        method="filter_label",
        help_text="Canonical label the issue carries.",
    )
    technology = filters.ChoiceFilter(
        # Issue analysis never finds markup (``technologies.detect``).
        choices=sorted((slug, slug) for slug in SKILLS_BY_SLUG if slug not in MARKUP),
        method="filter_technology",
        help_text="Catalog skill slug the issue mentions, e.g. django.",
    )

    class Meta:
        model = RecommendedIssue
        fields = ["contribution_type"]

    def filter_label(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(issue__labels__contains=[value])

    def filter_technology(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(issue__technologies__contains=[{"slug": value}])


class IssueListView(ListAPIView[RecommendedIssue]):
    """The relevant issues of all the user's recommendations, best first. No score is exposed."""

    serializer_class = IssueListItemSerializer
    pagination_class = ListPagination
    filterset_class = IssueFilter

    def get_queryset(self) -> QuerySet[RecommendedIssue]:
        if getattr(self, "swagger_fake_view", False):  # schema generation: no request user
            return RecommendedIssue.objects.none()
        return (
            RecommendedIssue.objects.filter(
                recommendation__developer__user=current_user(self.request)
            )
            .select_related("issue", "recommendation__repository")
            # Large columns the list does not show.
            .defer(
                "issue__body",
                "issue__raw_labels",
                "issue__technologies",
                "issue__contribution_type_evidence",
                "issue__difficulty_evidence",
                "recommendation__technologies",
                "recommendation__signal_scores",
            )
            .order_by("-score", "recommendation__rank", "rank", "pk")
        )

    @extend_schema(
        operation_id="issues_list",
        responses={200: IssueListItemSerializer(many=True), **error_responses(400, 401)},
    )
    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        return super().get(request, *args, **kwargs)


class IssueDetailView(APIView):
    @extend_schema(
        operation_id="issues_retrieve",
        responses={200: IssueDetailSerializer, **error_responses(401, 404)},
    )
    def get(self, request: Request, pk: int) -> Response:
        user = current_user(request)
        relevant = (
            RecommendedIssue.objects.filter(issue_id=pk, recommendation__developer__user=user)
            .select_related("issue__repository", "recommendation__repository")
            .order_by("recommendation__rank", "rank")
            .first()
        )
        if relevant is None:
            raise NotFound()
        skills = set(
            DeveloperSkill.objects.filter(profile__user=user, confidence__gt=0).values_list(
                "skill__slug", flat=True
            )
        )
        serializer = IssueDetailSerializer(relevant, context={"developer_skills": skills})
        return Response(serializer.data)
