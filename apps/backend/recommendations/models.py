import json
from typing import Any

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from developers.models import DeveloperProfile
from jobs.models import SyncJob
from repositories.models import ActivityLabel, Repository
from services.ranking import config
from services.text import join_names


class MatchLabel(models.TextChoices):
    STRONG = "strong"
    GOOD = "good"
    PARTIAL = "partial"


class RepositorySize(models.TextChoices):
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"
    UNKNOWN = "unknown"


class ReasonType(models.TextChoices):
    SKILL = "skill"
    LANGUAGE = "language"
    FRAMEWORK = "framework"
    INTEREST = "interest"
    ACTIVITY = "activity"
    OPENNESS = "openness"
    ISSUE_AVAILABILITY = "issue_availability"
    DIFFICULTY = "difficulty"


class ImmutableConfig(ValidationError):
    """A stored configuration's version, weights or params were changed."""


class ScoringConfig(models.Model):
    """A versioned set of signal weights and parameters (FR-REC-004). A version always means
    the same numbers: once stored, version, weights and params never change (``save`` refuses
    it); new numbers need a new version. ``is_active`` and ``description`` stay writable."""

    FIXED_FIELDS = ("version", "weights", "params")

    version = models.SlugField(max_length=64, unique=True)
    description = models.TextField(blank=True)
    weights = models.JSONField()
    params = models.JSONField()
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["is_active"], condition=Q(is_active=True), name="one_active_scoring_config"
            )
        ]

    def __str__(self) -> str:
        return self.version

    def save(self, *args: Any, **kwargs: Any) -> None:
        update_fields = kwargs.get("update_fields")
        touches_fixed = update_fields is None or set(update_fields) & set(self.FIXED_FIELDS)
        if not self._state.adding and touches_fixed:
            stored = ScoringConfig.objects.filter(pk=self.pk).values(*self.FIXED_FIELDS).first()
            if stored is None:
                # Django would insert it again under the same pk and version, with whatever
                # numbers this instance holds (REC-4).
                raise ImmutableConfig(
                    "A deleted scoring configuration cannot be saved again; "
                    "create a new version instead."
                )
            # Compared as stored: a tuple reads back as a list and is not a change.
            changed = [
                f
                for f in self.FIXED_FIELDS
                if stored[f] != json.loads(json.dumps(getattr(self, f)))
            ]
            if changed:
                raise ImmutableConfig(
                    f"A stored scoring configuration cannot change its {join_names(changed)}; "
                    "create a new version instead."
                )
        super().save(*args, **kwargs)

    def clean(self) -> None:
        if errors := config.validate(self.weights, self.params):
            raise ValidationError(errors)


class Recommendation(models.Model):
    """A ranked candidate repository for a developer (FR-REC-002). Upserted per developer and
    repository so its id survives regenerations; ``score`` and ``signal_scores`` are internal."""

    developer = models.ForeignKey(
        DeveloperProfile, on_delete=models.CASCADE, related_name="recommendations"
    )
    repository = models.ForeignKey(
        Repository, on_delete=models.CASCADE, related_name="recommendations"
    )
    scoring_config = models.ForeignKey(
        ScoringConfig, on_delete=models.PROTECT, related_name="recommendations"
    )
    score = models.FloatField()
    signal_scores = models.JSONField(default=dict)
    rank = models.PositiveIntegerField()
    match_label = models.CharField(max_length=10, choices=MatchLabel.choices)
    # Snapshots taken at generation, so list filters need no recomputation.
    technologies = models.JSONField(default=list, blank=True)
    activity_label = models.CharField(
        max_length=20, choices=ActivityLabel.choices, blank=True
    )  # "" when the repository has no activity snapshot
    size = models.CharField(max_length=10, choices=RepositorySize.choices)
    relevant_issue_count = models.PositiveSmallIntegerField(default=0)
    # Before the best were kept; 0 for rows from before it was recorded.
    matching_issue_count = models.PositiveIntegerField(default=0)
    issue_difficulties = models.JSONField(default=list, blank=True)  # distinct values
    issue_contribution_types = models.JSONField(default=list, blank=True)  # distinct values
    generated_at = models.DateTimeField()
    # The generation that put the repository into the list; later ones keep it. Null for rows
    # from before it was recorded: they are never shown as new.
    first_recommended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["developer", "rank"]
        constraints = [
            models.UniqueConstraint(
                fields=["developer", "repository"], name="unique_developer_recommendation"
            ),
            # Ranks start at 1; a positive field alone would store 0 (T-12).
            models.CheckConstraint(condition=Q(rank__gte=1), name="recommendation_rank_positive"),
        ]
        indexes = [models.Index(fields=["developer", "rank"], name="recommendation_rank_idx")]

    def __str__(self) -> str:
        return f"Recommendation({self.repository_id} for {self.developer_id}, #{self.rank})"


class RecommendationReason(models.Model):
    """Why a recommendation matches, built only from a non-zero signal's evidence (FR-REC-003)."""

    recommendation = models.ForeignKey(
        Recommendation, on_delete=models.CASCADE, related_name="reasons"
    )
    type = models.CharField(max_length=20, choices=ReasonType.choices)
    text = models.CharField(max_length=500)
    weight = models.FloatField()
    detail = models.JSONField(default=dict, blank=True)
    position = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["recommendation", "position"]

    def __str__(self) -> str:
        return f"{self.type}: {self.text}"


class SearchOutcome(models.TextChoices):
    """What a search for one project found. The rules are the filters' reason codes."""

    MATCH = "match"
    NO_MATCH = "no_match"
    NOT_FOUND = "not_found"
    OWN_REPOSITORY = "own_repository"
    ARCHIVED = "archived"
    FORK = "fork"
    INACTIVE = "inactive"
    NO_LICENSE = "no_license"
    NOT_CODE = "not_code"
    DISMISSED = "dismissed"
    UNCHECKED = "unchecked"


# In answers only, never stored: hidden when the search ran, restored since, so not compared.
RESTORED = "restored"


class KeywordSearch(models.Model):
    """A developer's latest keyword search on GitHub; a new one replaces it. Its results are
    separate from the candidate pool and the recommendations. The counts are set with the
    results: ``left_out_count`` was analyzed but is not a match, ``unchecked_count`` was found
    but could not be analyzed. ``incomplete``: GitHub answered a query only in part, so
    projects may be missing. ``keyword`` may name one project (``owner/name``); ``outcome`` is
    set only then."""

    developer = models.OneToOneField(
        DeveloperProfile, on_delete=models.CASCADE, related_name="keyword_search"
    )
    job = models.OneToOneField(SyncJob, on_delete=models.CASCADE, related_name="keyword_search")
    keyword = models.CharField(max_length=140)  # GitHub's longest owner/name
    started_at = models.DateTimeField()
    analyzed_count = models.PositiveSmallIntegerField(default=0)
    left_out_count = models.PositiveSmallIntegerField(default=0)
    unchecked_count = models.PositiveSmallIntegerField(default=0)
    incomplete = models.BooleanField(default=False)
    outcome = models.CharField(max_length=20, choices=SearchOutcome.choices, blank=True)

    class Meta:
        verbose_name_plural = "keyword searches"

    def __str__(self) -> str:
        return f"KeywordSearch(developer={self.developer_id})"  # the keyword is user data


class KeywordSearchResult(models.Model):
    """A repository found by a keyword search that matches the profile, as ranked then.
    ``reasons`` holds what ``RecommendationReason`` holds: text built only from signals."""

    search = models.ForeignKey(KeywordSearch, on_delete=models.CASCADE, related_name="results")
    repository = models.ForeignKey(
        Repository, on_delete=models.CASCADE, related_name="keyword_search_results"
    )
    position = models.PositiveSmallIntegerField()
    match_label = models.CharField(max_length=10, choices=MatchLabel.choices)
    technologies = models.JSONField(default=list, blank=True)
    activity_label = models.CharField(max_length=20, choices=ActivityLabel.choices, blank=True)
    relevant_issue_count = models.PositiveSmallIntegerField(default=0)
    # Best first. An issue closed since is deleted, so an id may lead nowhere.
    issue_ids = models.JSONField(default=list, blank=True)
    reasons = models.JSONField(default=list, blank=True)  # [{type, text, detail}], best first

    class Meta:
        ordering = ["search", "position"]
        constraints = [
            models.UniqueConstraint(
                fields=["search", "repository"], name="unique_keyword_search_result"
            )
        ]

    def __str__(self) -> str:
        return f"{self.search_id}:{self.repository_id}"
