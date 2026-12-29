from typing import cast

from django.db.models import Count, IntegerField, Model, OuterRef, Prefetch, QuerySet, Subquery
from django.db.models.functions import Coalesce
from django_filters import rest_framework as filters
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.generics import ListAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.authentication import current_user
from core.serializers import error_responses
from services.profiling.choice import UnknownEntry, hide
from services.profiling.goals import set_goals
from services.profiling.taxonomy import SKILLS_BY_SLUG

from .models import (
    EVIDENCE_ORDER,
    DeveloperInterest,
    DeveloperProfile,
    DeveloperSkill,
    InterestEvidence,
    Skill,
    SkillCategory,
    SkillEvidence,
)
from .serializers import (
    DeveloperInterestSerializer,
    DeveloperProfileSerializer,
    DeveloperSkillSerializer,
    HiddenEntriesSerializer,
    LearningGoalsSerializer,
    SkillSerializer,
)


class NotAnalyzed(NotFound):
    default_code = "not_analyzed"
    default_detail = "Your developer profile has not been built yet."


def _count_of(model: type[Model]) -> Coalesce:
    """Rows of ``model`` for the profile: a subquery each, so two counts never join each
    other's rows (skills times interests)."""
    rows = (
        model._default_manager.filter(profile=OuterRef("pk"))
        .order_by()
        .values("profile")
        .annotate(n=Count("pk"))
        .values("n")
    )
    return Coalesce(Subquery(rows, output_field=IntegerField()), 0)


class DeveloperProfileView(APIView):
    """The analyzed developer profile. Stored data only: never calls GitHub."""

    @extend_schema(
        operation_id="profile_retrieve",
        responses={200: DeveloperProfileSerializer, **error_responses(401, 404)},
    )
    def get(self, request: Request) -> Response:
        profile = (
            DeveloperProfile.objects.filter(user=current_user(request))
            .annotate(
                skill_count=_count_of(DeveloperSkill),
                interest_count=_count_of(DeveloperInterest),
            )
            .first()
        )
        if profile is None:
            raise NotAnalyzed()
        return Response(DeveloperProfileSerializer(profile).data)


class HiddenEntriesView(APIView):
    @extend_schema(
        operation_id="profile_hidden",
        request=HiddenEntriesSerializer,
        responses={200: HiddenEntriesSerializer, **error_responses(400, 401, 403, 404)},
    )
    def put(self, request: Request) -> Response:
        """Replace the set of skills and interests hidden from the profile. A changed set starts
        an analysis of the stored data in the background."""
        body = HiddenEntriesSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        try:
            profile = hide(current_user(request), **body.validated_data)
        except UnknownEntry:
            raise ValidationError("Only skills and interests of the catalog.") from None
        if profile is None:
            raise NotAnalyzed()
        return Response(
            HiddenEntriesSerializer(
                {"skills": profile.hidden_skills, "interests": profile.hidden_interests}
            ).data
        )


class LearningGoalsView(APIView):
    @extend_schema(
        operation_id="profile_goals",
        request=LearningGoalsSerializer,
        responses={200: LearningGoalsSerializer, **error_responses(400, 401, 403, 404)},
    )
    def put(self, request: Request) -> Response:
        """Replace the skills the user wants to learn. A changed list starts a search for
        projects in the background."""
        body = LearningGoalsSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        try:
            profile = set_goals(current_user(request), body.validated_data["skills"])
        except UnknownEntry:
            raise ValidationError({"skills": "Only skills of the catalog."}) from None
        if profile is None:
            raise NotAnalyzed()
        return Response(LearningGoalsSerializer({"skills": profile.learning_goals}).data)


class SkillCatalogView(APIView):
    """Every skill of the catalog by name, in one answer: a fixed list from the code."""

    @extend_schema(
        operation_id="skill_catalog",
        responses={200: SkillSerializer(many=True), **error_responses(401)},
    )
    def get(self, request: Request) -> Response:
        skills = sorted(SKILLS_BY_SLUG.values(), key=lambda skill: skill.name.lower())
        # Catalog entries have the fields of a stored skill.
        return Response(SkillSerializer(cast(list[Skill], skills), many=True).data)


class ProfileListPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 200


# django-filter ships no type information.
class SkillFilter(filters.FilterSet):  # type: ignore[misc]
    category = filters.ChoiceFilter(field_name="skill__category", choices=SkillCategory.choices)

    class Meta:
        model = DeveloperSkill
        fields = ["category"]


class SkillListView(ListAPIView[DeveloperSkill]):
    """Detected skills with their evidence, highest confidence first."""

    serializer_class = DeveloperSkillSerializer
    pagination_class = ProfileListPagination
    filterset_class = SkillFilter

    def get_queryset(self) -> QuerySet[DeveloperSkill]:
        if getattr(self, "swagger_fake_view", False):  # schema generation: no request user
            return DeveloperSkill.objects.none()
        evidence = SkillEvidence.objects.select_related("repository").order_by(*EVIDENCE_ORDER)
        return (
            DeveloperSkill.objects.filter(profile__user=current_user(self.request))
            .select_related("skill")
            .prefetch_related(Prefetch("evidence", queryset=evidence))
            .order_by("-confidence", "skill__name", "pk")
        )

    @extend_schema(
        operation_id="profile_skills",
        responses={200: DeveloperSkillSerializer(many=True), **error_responses(401)},
    )
    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        return super().get(request, *args, **kwargs)


class InterestListView(ListAPIView[DeveloperInterest]):
    """Detected interests with their evidence, strongest first."""

    serializer_class = DeveloperInterestSerializer
    pagination_class = ProfileListPagination
    filter_backends = []

    def get_queryset(self) -> QuerySet[DeveloperInterest]:
        if getattr(self, "swagger_fake_view", False):  # schema generation: no request user
            return DeveloperInterest.objects.none()
        evidence = InterestEvidence.objects.select_related("repository").order_by(*EVIDENCE_ORDER)
        return (
            DeveloperInterest.objects.filter(profile__user=current_user(self.request))
            .select_related("interest")
            .prefetch_related(Prefetch("evidence", queryset=evidence))
            .order_by("-strength", "interest__name", "pk")
        )

    @extend_schema(
        operation_id="profile_interests",
        responses={200: DeveloperInterestSerializer(many=True), **error_responses(401)},
    )
    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        return super().get(request, *args, **kwargs)
