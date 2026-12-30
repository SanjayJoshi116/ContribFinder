"""Feedback, saved and dismissed API shapes (spec: recommendation-feedback)."""

from typing import Any

from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from recommendations.models import MatchLabel, Recommendation
from recommendations.serializers import ReasonSerializer, SearchIssueSerializer
from repositories.models import ActivityLabel, Repository
from repositories.serializers import CandidateRepositorySerializer
from services.feedback import CLIENT_ACTIONS, not_recommended_reason
from services.matching.features import current_activity
from services.repositories.staleness import former_name, is_released_name

from .models import (
    DismissedRepository,
    DismissReason,
    FeedbackAction,
    NotRecommendedReason,
    SavedRepository,
)


class FeedbackSerializer(serializers.Serializer[dict[str, Any]]):
    action = serializers.ChoiceField(
        choices=[str(action) for action in CLIENT_ACTIONS],
        help_text="Saves and dismissals are recorded by their own endpoints.",
    )
    issue_id = serializers.IntegerField(
        required=False,
        help_text="Required for opened_issue: one of the recommendation's relevant issues.",
    )

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        opened_issue = attrs["action"] == FeedbackAction.OPENED_ISSUE
        if opened_issue and attrs.get("issue_id") is None:
            raise serializers.ValidationError({"issue_id": "Required for opened_issue."})
        if not opened_issue and "issue_id" in attrs:
            raise serializers.ValidationError({"issue_id": "Only allowed for opened_issue."})
        return attrs


class DismissSerializer(serializers.Serializer[dict[str, Any]]):
    reason = serializers.ChoiceField(
        choices=DismissReason.choices,
        required=False,
        help_text="Optional: why the project is not for the user. Never used for ranking.",
    )


class DismissReasonSerializer(serializers.Serializer[dict[str, Any]]):
    reason = serializers.ChoiceField(
        choices=DismissReason.choices, help_text="Replaces the reason given before, if any."
    )


class SaveResultSerializer(serializers.Serializer[dict[str, bool]]):
    saved = serializers.BooleanField()


class SavedRecommendationSerializer(serializers.ModelSerializer[Recommendation]):
    match_label = serializers.ChoiceField(choices=MatchLabel.choices, read_only=True)
    reasons = ReasonSerializer(many=True, read_only=True)

    class Meta:
        model = Recommendation
        fields = ["id", "match_label", "reasons", "relevant_issue_count"]
        read_only_fields = fields


class SavedMatchSerializer(serializers.ModelSerializer[SavedRepository]):
    match_label = serializers.ChoiceField(choices=MatchLabel.choices, read_only=True)
    reasons = ReasonSerializer(source="match_reasons", many=True, read_only=True)
    issues = SearchIssueSerializer(
        source="open_issues",  # issues.queries.attach_open_issues
        many=True,
        read_only=True,
        help_text="Relevant issues that are still open, best first.",
    )

    class Meta:
        model = SavedRepository
        fields = ["match_label", "reasons", "issues"]
        read_only_fields = fields


class ListedRepositorySerializer(CandidateRepositorySerializer):
    """A repository that stays listed after another one took its name on GitHub: its stored
    address then opens the other one."""

    full_name = serializers.SerializerMethodField()
    html_url = serializers.SerializerMethodField(
        help_text="Null while its name on GitHub belongs to another repository."
    )

    def get_full_name(self, obj: Repository) -> str:
        return former_name(obj.full_name)

    @extend_schema_field(serializers.URLField(allow_null=True))
    def get_html_url(self, obj: Repository) -> str | None:
        return None if is_released_name(obj.full_name) else obj.html_url


class SavedRepositorySerializer(serializers.ModelSerializer[SavedRepository]):
    repository_id = serializers.IntegerField(read_only=True)
    repository = ListedRepositorySerializer(read_only=True)
    activity_label = serializers.SerializerMethodField(
        help_text="Current activity label; empty when unknown."
    )
    recommendation = serializers.SerializerMethodField(
        help_text="The current recommendation, or null when it is not recommended."
    )
    not_recommended_reason = serializers.SerializerMethodField(
        help_text="Null when it is recommended."
    )
    match = serializers.SerializerMethodField(
        help_text="How it matched at the last generation; only with the reason `matches`."
    )
    contributed = serializers.BooleanField(
        read_only=True, help_text="A merged pull request or push of the user there is stored."
    )

    class Meta:
        model = SavedRepository
        fields = [
            "repository_id",
            "repository",
            "saved_at",
            "activity_label",
            "recommendation",
            "not_recommended_reason",
            "match",
            "contributed",
        ]
        read_only_fields = fields

    @extend_schema_field(serializers.ChoiceField(choices=ActivityLabel.choices, allow_blank=True))
    def get_activity_label(self, obj: SavedRepository) -> str:
        snapshots = obj.repository.latest_snapshots  # type: ignore[attr-defined]
        if not snapshots:
            return ""
        return current_activity(snapshots[0], obj.repository.pushed_at, timezone.now())[1]

    @extend_schema_field(SavedRecommendationSerializer(allow_null=True))
    def get_recommendation(self, obj: SavedRepository) -> dict[str, Any] | None:
        recs = obj.repository.user_recommendations  # type: ignore[attr-defined]
        return SavedRecommendationSerializer(recs[0]).data if recs else None

    @extend_schema_field(
        serializers.ChoiceField(choices=NotRecommendedReason.choices, allow_null=True)
    )
    def get_not_recommended_reason(self, obj: SavedRepository) -> str | None:
        recommended = obj.repository.user_recommendations  # type: ignore[attr-defined]
        return None if recommended else not_recommended_reason(obj)

    @extend_schema_field(SavedMatchSerializer(allow_null=True))
    def get_match(self, obj: SavedRepository) -> dict[str, Any] | None:
        if self.get_not_recommended_reason(obj) != NotRecommendedReason.MATCHES:
            return None
        return SavedMatchSerializer(obj).data


class DismissedRepositorySerializer(serializers.ModelSerializer[DismissedRepository]):
    repository_id = serializers.IntegerField(read_only=True)
    repository = ListedRepositorySerializer(read_only=True)
    reason = serializers.SerializerMethodField(help_text="The reason given, or null when none.")

    class Meta:
        model = DismissedRepository
        fields = ["repository_id", "repository", "dismissed_at", "reason"]
        read_only_fields = fields

    @extend_schema_field(serializers.ChoiceField(choices=DismissReason.choices, allow_null=True))
    def get_reason(self, obj: DismissedRepository) -> str | None:
        return obj.reason or None
