"""Recommendation API shapes (spec: recommendations-view). The numeric score, rank and signal
values are internal ranking data and deliberately absent: users see the match label and the
reasons behind it."""

import html
import re
from typing import Any

from django.conf import settings
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from issues.models import ContributionType, Difficulty, Issue, RecommendedIssue
from jobs.models import JobStatus
from jobs.serializers import SyncJobSerializer
from repositories.models import ActivityLabel, IssueLanguage, Repository, RepositorySnapshot
from repositories.serializers import CandidateRepositorySerializer
from services.keyword_search import query
from services.matching.features import current_activity
from services.profiling.text import plain_text

from .models import (
    RESTORED,
    KeywordSearch,
    KeywordSearchResult,
    MatchLabel,
    Recommendation,
    RecommendationReason,
    RepositorySize,
    SearchOutcome,
)

# Markdown marks, never word characters: `_` only at a word's edge (``my_package`` keeps it),
# `~` only as strikethrough (``~~``), so ``~/.config`` survives (REC-10).
_MARKDOWN_NOISE = re.compile(r"[#*>`|]+|~~+|(?<!\w)_+|_+(?!\w)|!\[[^\]]*\]|\[|\]")
_WHITESPACE = re.compile(r"\s+")


def readme_excerpt(content: str, limit: int) -> str:
    """Plain-text start of a README, cut at a word boundary: a word ending at ``limit`` is
    kept (REC-8). Entities such as ``&amp;`` read as the character they stand for."""
    prose = html.unescape(plain_text(content))
    text = _WHITESPACE.sub(" ", _MARKDOWN_NOISE.sub(" ", prose)).strip()
    if len(text) <= limit:
        return text
    cut = text[: limit + 1].rsplit(" ", 1)[0][:limit].rstrip()
    return f"{cut}…"


class TechnologySerializer(serializers.Serializer[dict[str, Any]]):
    slug = serializers.CharField()
    name = serializers.CharField()
    category = serializers.CharField()
    matched = serializers.BooleanField()


class ReasonSerializer(serializers.ModelSerializer[RecommendationReason]):
    class Meta:
        model = RecommendationReason
        fields = ["type", "text", "detail"]
        read_only_fields = fields


class IssueReasonSerializer(serializers.Serializer[dict[str, Any]]):
    type = serializers.ChoiceField(
        choices=["technology", "language", "difficulty", "approachability"]
    )
    text = serializers.CharField()
    detail = serializers.DictField()


class IssueNotesSerializer(serializers.Serializer[RecommendedIssue]):
    """What is known about work on the issue: in the relevant issues and the issue detail."""

    open_pull_request_updated_at = serializers.DateTimeField(
        allow_null=True,
        read_only=True,
        help_text="Last change of an open pull request that says it closes the issue; "
        "null when none was seen among the recently updated ones.",
    )
    offered_at = serializers.DateTimeField(
        allow_null=True,
        read_only=True,
        help_text="Newest offer by somebody outside the project to work on the issue; null when "
        "none was seen.",
    )
    opened_by_project = serializers.BooleanField(
        source="issue.opened_by_project",
        read_only=True,
        help_text="Opened by an owner, member or collaborator. False when GitHub shows none.",
    )


class RelevantIssueSerializer(IssueNotesSerializer, serializers.ModelSerializer[RecommendedIssue]):
    """A relevant issue of a recommendation, without its internal score."""

    id = serializers.IntegerField(source="issue.id", read_only=True)
    number = serializers.IntegerField(source="issue.number", read_only=True)
    title = serializers.CharField(source="issue.title", read_only=True)
    url = serializers.URLField(source="issue.html_url", read_only=True)
    labels = serializers.ListField(
        child=serializers.CharField(),
        source="issue.labels",
        read_only=True,
        help_text="Canonical label categories (ContribFinder analysis).",
    )
    contribution_type = serializers.ChoiceField(
        choices=ContributionType.choices, source="issue.contribution_type", read_only=True
    )
    difficulty = serializers.ChoiceField(
        choices=Difficulty.choices,
        source="issue.difficulty",
        read_only=True,
        help_text="Estimated; unknown when the evidence is not enough.",
    )
    reasons = IssueReasonSerializer(many=True, read_only=True)

    class Meta:
        model = RecommendedIssue
        fields = [
            "id",
            "number",
            "title",
            "url",
            "labels",
            "contribution_type",
            "difficulty",
            "open_pull_request_updated_at",
            "offered_at",
            "opened_by_project",
            "reasons",
        ]
        read_only_fields = fields


class OpennessSerializer(serializers.ModelSerializer[Repository]):
    """Observable contribution affordances; null means not yet known."""

    contributing = serializers.BooleanField(source="has_contributing", allow_null=True)
    code_of_conduct = serializers.BooleanField(source="has_code_of_conduct", allow_null=True)
    issue_templates = serializers.BooleanField(source="has_issue_templates", allow_null=True)
    pull_request_template = serializers.BooleanField(
        source="has_pull_request_template", allow_null=True
    )
    good_first_issue = serializers.BooleanField(
        source="has_good_first_issue_label", allow_null=True
    )
    help_wanted = serializers.BooleanField(source="has_help_wanted_label", allow_null=True)

    class Meta:
        model = Repository
        fields = [
            "contributing",
            "code_of_conduct",
            "issue_templates",
            "pull_request_template",
            "good_first_issue",
            "help_wanted",
        ]
        read_only_fields = fields


class SetupSerializer(serializers.ModelSerializer[Repository]):
    """Setup facts seen at the repository root: true found, false not found there, null not
    yet known. Shown only, never scored."""

    ci = serializers.BooleanField(source="has_ci", allow_null=True)
    tests = serializers.BooleanField(source="has_tests", allow_null=True)
    dev_environment = serializers.BooleanField(source="has_dev_environment", allow_null=True)
    docker_compose = serializers.BooleanField(source="has_docker_compose", allow_null=True)

    class Meta:
        model = Repository
        fields = ["ci", "tests", "dev_environment", "docker_compose"]
        read_only_fields = fields


class RecommendationSerializer(serializers.ModelSerializer[Recommendation]):
    repository_id = serializers.IntegerField(
        read_only=True, help_text="For the saved and dismissed endpoints."
    )
    repository = CandidateRepositorySerializer(read_only=True)
    match_label = serializers.ChoiceField(choices=MatchLabel.choices, read_only=True)
    technologies = TechnologySerializer(many=True, read_only=True)
    reasons = ReasonSerializer(many=True, read_only=True)
    activity_label = serializers.ChoiceField(
        choices=ActivityLabel.choices,
        allow_blank=True,
        read_only=True,
        help_text="Empty when the repository's activity is unknown.",
    )
    size = serializers.ChoiceField(choices=RepositorySize.choices, read_only=True)
    openness = OpennessSerializer(source="repository", read_only=True)
    setup = SetupSerializer(source="repository", read_only=True)
    saved = serializers.BooleanField(read_only=True, help_text="Whether the user saved it.")
    is_new = serializers.BooleanField(
        read_only=True, help_text="Entered the list since the last completed sync started."
    )
    contributed = serializers.BooleanField(
        read_only=True, help_text="A merged pull request or push of the user there is stored."
    )
    relevant_issue_count = serializers.IntegerField(read_only=True)
    issue_language = serializers.ChoiceField(
        choices=IssueLanguage.choices,
        allow_blank=True,
        read_only=True,
        source="repository.issue_language",
        help_text="Language or script of many issue titles; empty when none stands out.",
    )

    class Meta:
        model = Recommendation
        fields = [
            "id",
            "repository_id",
            "repository",
            "match_label",
            "technologies",
            "reasons",
            "activity_label",
            "size",
            "openness",
            "setup",
            "saved",
            "is_new",
            "contributed",
            "relevant_issue_count",
            "issue_language",
            "generated_at",
        ]
        read_only_fields = fields


class LanguageShareSerializer(serializers.Serializer[dict[str, Any]]):
    language = serializers.CharField()
    share = serializers.FloatField(help_text="Fraction of the repository's code, 0..1.")


class ActivitySignalsSerializer(serializers.ModelSerializer[RepositorySnapshot]):
    class Meta:
        model = RepositorySnapshot
        fields = [
            "captured_at",
            "days_since_push",
            "commits_90d",
            "prs_merged_90d",
            "prs_sample_capped",
            "occasional_mergers_90d",
            "contributors",
            "latest_release_at",
            "open_issues",
        ]
        read_only_fields = fields


class RecommendationDetailSerializer(RecommendationSerializer):
    languages = serializers.SerializerMethodField()
    readme_excerpt = serializers.SerializerMethodField()
    contributing_url = serializers.URLField(
        source="repository.contributing_url",
        read_only=True,
        help_text="The contributing guide on GitHub; empty when its address is not known.",
    )
    activity_signals = serializers.SerializerMethodField()
    matching_issue_count = serializers.IntegerField(
        read_only=True,
        help_text="Issues that fit before the best were kept; 0 when not recorded yet.",
    )
    issues = RelevantIssueSerializer(
        source="recommended_issues", many=True, read_only=True, help_text="Best first."
    )

    class Meta(RecommendationSerializer.Meta):
        fields = [
            *RecommendationSerializer.Meta.fields,
            "languages",
            "readme_excerpt",
            "contributing_url",
            "activity_signals",
            "matching_issue_count",
            "issues",
        ]
        read_only_fields = fields

    @extend_schema_field(LanguageShareSerializer(many=True))
    def get_languages(self, obj: Recommendation) -> list[dict[str, Any]]:
        languages = sorted(obj.repository.languages.all(), key=lambda lang: -lang.bytes)
        total = sum(lang.bytes for lang in languages) or 1
        return [
            {"language": lang.language, "share": round(lang.bytes / total, 4)} for lang in languages
        ]

    def get_readme_excerpt(self, obj: Recommendation) -> str:
        readme = getattr(obj.repository, "readme", None)
        if readme is None:
            return ""
        return readme_excerpt(readme.content, settings.RECOMMENDATION_README_EXCERPT_CHARS)

    @extend_schema_field(ActivitySignalsSerializer(allow_null=True))
    def get_activity_signals(self, obj: Recommendation) -> dict[str, Any] | None:
        """The latest snapshot's signals, with the push age as the recommendation's activity
        label and reason measured it (at generation), so the page never contradicts itself."""
        snapshots = obj.repository.latest_snapshots  # type: ignore[attr-defined]
        if not snapshots:
            return None
        days, _ = current_activity(snapshots[0], obj.repository.pushed_at, obj.generated_at)
        return {**ActivitySignalsSerializer(snapshots[0]).data, "days_since_push": days}


class RecommendationStatusSerializer(serializers.Serializer[dict[str, Any]]):
    job = SyncJobSerializer(allow_null=True)
    last_generated_at = serializers.DateTimeField(allow_null=True)
    count = serializers.IntegerField()
    config_version = serializers.CharField(allow_null=True)


class KeywordSearchStartSerializer(serializers.Serializer[dict[str, Any]]):
    keyword = serializers.CharField(
        min_length=query.MIN_LENGTH,
        max_length=query.MAX_INPUT_LENGTH,
        help_text="A keyword, or one project as owner/name or as its GitHub address.",
    )

    def validate_keyword(self, value: str) -> str:
        keyword = query.project(value) or query.normalize(value)
        if keyword is None:
            raise serializers.ValidationError(
                f"Use at most {query.MAX_WORDS} words ({query.MAX_LENGTH} characters) of letters, "
                "digits and . + # - _, or one project as owner/name."
            )
        return keyword


class SearchIssueSerializer(serializers.ModelSerializer[Issue]):
    url = serializers.URLField(source="html_url", read_only=True)
    contribution_type = serializers.ChoiceField(choices=ContributionType.choices, read_only=True)

    class Meta:
        model = Issue
        fields = ["number", "title", "contribution_type", "url"]
        read_only_fields = fields


class KeywordSearchResultSerializer(serializers.ModelSerializer[KeywordSearchResult]):
    repository_id = serializers.IntegerField(read_only=True)
    repository = CandidateRepositorySerializer(read_only=True)
    technologies = TechnologySerializer(many=True, read_only=True)
    reasons = ReasonSerializer(many=True, read_only=True)
    activity_label = serializers.ChoiceField(
        choices=ActivityLabel.choices,
        allow_blank=True,
        read_only=True,
        help_text="Empty when the repository's activity is unknown.",
    )
    saved = serializers.BooleanField(read_only=True)
    issues = SearchIssueSerializer(
        source="open_issues",  # issues.queries.attach_open_issues
        many=True,
        read_only=True,
        help_text="Relevant issues that are still open, best first. Empty for a search from "
        "before they were stored, whatever `relevant_issue_count` says.",
    )

    class Meta:
        model = KeywordSearchResult
        fields = [
            "repository_id",
            "repository",
            "match_label",
            "technologies",
            "reasons",
            "activity_label",
            "relevant_issue_count",
            "issues",
            "saved",
        ]
        read_only_fields = fields


class KeywordSearchSerializer(serializers.Serializer[KeywordSearch | dict[str, Any]]):
    job = SyncJobSerializer(allow_null=True)
    keyword = serializers.CharField(allow_null=True)
    started_at = serializers.DateTimeField(allow_null=True)
    analyzed_count = serializers.IntegerField()
    left_out_count = serializers.IntegerField(
        help_text="Analyzed repositories that do not match the profile."
    )
    unchecked_count = serializers.IntegerField(
        help_text="Repositories found that could not be analyzed, so their match is unknown."
    )
    incomplete = serializers.BooleanField(
        help_text="GitHub answered the search only in part, so projects may be missing."
    )
    outcome = serializers.SerializerMethodField(
        help_text="Of a completed search for one project; null for a keyword."
    )
    hidden_count = serializers.IntegerField(
        help_text="Results left out because the user has dismissed them."
    )
    results = KeywordSearchResultSerializer(many=True, help_text="Best first.")

    @extend_schema_field(
        serializers.ChoiceField(
            choices=[*SearchOutcome.choices, (RESTORED, "Restored")], allow_null=True
        )
    )
    def get_outcome(self, obj: KeywordSearch | dict[str, Any]) -> str | None:
        if isinstance(obj, dict) or obj.job.status != JobStatus.COMPLETED:
            return None  # a rule may already be recorded while the job runs
        return obj.outcome or None
