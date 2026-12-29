from collections import Counter
from collections.abc import Mapping
from typing import Any

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from repositories.models import Repository
from services.profiling.goals import MAX_GOALS
from services.profiling.taxonomy import INTERESTS_BY_SLUG, SKILLS_BY_SLUG, InterestDef, SkillDef

from .models import (
    DeveloperInterest,
    DeveloperProfile,
    DeveloperSkill,
    Interest,
    InterestEvidence,
    Skill,
    SkillEvidence,
    SkillSource,
)


class ProfileLanguageSerializer(serializers.Serializer[dict[str, Any]]):
    name = serializers.CharField()
    bytes = serializers.IntegerField()
    share = serializers.FloatField()
    repo_count = serializers.IntegerField()


class CatalogEntrySerializer(serializers.Serializer[dict[str, str]]):
    slug = serializers.CharField()
    name = serializers.CharField()


def _named(slugs: list[str], catalog: Mapping[str, SkillDef | InterestDef]) -> list[dict[str, str]]:
    """Stored slugs with their names, in stored order; one that left the catalog is dropped."""
    return [{"slug": slug, "name": catalog[slug].name} for slug in slugs if slug in catalog]


def _by_name(entries: list[dict[str, str]]) -> list[dict[str, str]]:
    return sorted(entries, key=lambda entry: entry["name"].lower())


class DeveloperProfileSerializer(serializers.ModelSerializer[DeveloperProfile]):
    """The analyzed profile. The experience level is an internal matching signal and is
    deliberately not part of this representation (SRS-2 §17)."""

    languages = ProfileLanguageSerializer(many=True, read_only=True)
    skill_count = serializers.IntegerField(read_only=True)
    interest_count = serializers.IntegerField(read_only=True)
    hidden_skills = serializers.SerializerMethodField()
    hidden_interests = serializers.SerializerMethodField()
    learning_goals = serializers.SerializerMethodField()

    class Meta:
        model = DeveloperProfile
        fields = [
            "summary",
            "languages",
            "preferred_project_size",
            "preferred_issue_difficulty",
            "analyzed_at",
            "skill_count",
            "interest_count",
            "hidden_skills",
            "hidden_interests",
            "learning_goals",
        ]
        read_only_fields = fields

    @extend_schema_field(CatalogEntrySerializer(many=True))
    def get_hidden_skills(self, profile: DeveloperProfile) -> list[dict[str, str]]:
        return _by_name(_named(profile.hidden_skills, SKILLS_BY_SLUG))

    @extend_schema_field(CatalogEntrySerializer(many=True))
    def get_hidden_interests(self, profile: DeveloperProfile) -> list[dict[str, str]]:
        return _by_name(_named(profile.hidden_interests, INTERESTS_BY_SLUG))

    @extend_schema_field(CatalogEntrySerializer(many=True))
    def get_learning_goals(self, profile: DeveloperProfile) -> list[dict[str, str]]:
        """In the user's order."""
        return _named(profile.learning_goals, SKILLS_BY_SLUG)


class LearningGoalsSerializer(serializers.Serializer[dict[str, list[str]]]):
    """The complete list of skills the user wants to learn, as catalog slugs."""

    skills = serializers.ListField(child=serializers.CharField(), max_length=MAX_GOALS)


class HiddenEntriesSerializer(serializers.Serializer[dict[str, list[str]]]):
    """The complete set of skills and interests hidden from the profile, as catalog slugs."""

    skills = serializers.ListField(child=serializers.CharField())
    interests = serializers.ListField(child=serializers.CharField())


class EvidenceRepositorySerializer(serializers.ModelSerializer[Repository]):
    class Meta:
        model = Repository
        fields = ["full_name", "html_url"]
        read_only_fields = fields


class SkillEvidenceSerializer(serializers.ModelSerializer[SkillEvidence]):
    repository = EvidenceRepositorySerializer(read_only=True, allow_null=True)

    class Meta:
        model = SkillEvidence
        fields = ["source", "repository", "detail", "observed_at"]
        read_only_fields = fields


class EvidenceSummarySerializer(serializers.Serializer[DeveloperSkill]):
    """Counts computed from the (prefetched) evidence of one skill."""

    by_source = serializers.DictField(child=serializers.IntegerField())
    repository_count = serializers.IntegerField()
    last_observed_at = serializers.DateTimeField(allow_null=True)

    def to_representation(self, instance: DeveloperSkill) -> dict[str, Any]:
        evidence = list(instance.evidence.all())
        counts = Counter(e.source for e in evidence)
        return {
            "by_source": {s: counts[s] for s in SkillSource.values if counts[s]},
            "repository_count": len({e.repository_id for e in evidence if e.repository_id}),
            "last_observed_at": serializers.DateTimeField().to_representation(
                instance.last_observed_at
            )
            if instance.last_observed_at
            else None,
        }


class SkillSerializer(serializers.ModelSerializer[Skill]):
    class Meta:
        model = Skill
        fields = ["slug", "name", "category"]
        read_only_fields = fields


class DeveloperSkillSerializer(serializers.ModelSerializer[DeveloperSkill]):
    """``confidence`` (0-1) drives ranking and bar width; the UI never prints it."""

    skill = SkillSerializer(read_only=True)
    evidence_summary = EvidenceSummarySerializer(source="*", read_only=True)
    evidence = SkillEvidenceSerializer(many=True, read_only=True)

    class Meta:
        model = DeveloperSkill
        fields = ["id", "skill", "confidence", "evidence_summary", "evidence"]
        read_only_fields = fields


class InterestSerializer(serializers.ModelSerializer[Interest]):
    class Meta:
        model = Interest
        fields = ["slug", "name"]
        read_only_fields = fields


class InterestEvidenceSerializer(serializers.ModelSerializer[InterestEvidence]):
    repository = EvidenceRepositorySerializer(read_only=True, allow_null=True)

    class Meta:
        model = InterestEvidence
        fields = ["source", "repository", "detail", "observed_at"]
        read_only_fields = fields


class DeveloperInterestSerializer(serializers.ModelSerializer[DeveloperInterest]):
    interest = InterestSerializer(read_only=True)
    evidence = InterestEvidenceSerializer(many=True, read_only=True)

    class Meta:
        model = DeveloperInterest
        fields = ["id", "interest", "strength", "evidence"]
        read_only_fields = fields
