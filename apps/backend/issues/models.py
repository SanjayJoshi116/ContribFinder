from datetime import datetime

from django.db import models

from developers.models import IssueDifficulty

# Shared with the developer profile's preferred issue difficulty: one choice set.
Difficulty = IssueDifficulty


class DifficultySignal(models.TextChoices):
    """The signals ``services/issues/classify.difficulty`` writes into ``difficulty_evidence``.
    Declared in the API schema, so the issue page's words for each are checked by ``tsc``."""

    LABEL = "label"
    BODY_LENGTH = "body_length"
    TECHNOLOGY_COUNT = "technology_count"
    CONTRIBUTION_TYPE = "contribution_type"
    COMMENTS = "comments"


class ContributionType(models.TextChoices):
    CODE = "code"
    DOCUMENTATION = "documentation"
    TESTING = "testing"
    BUG_FIX = "bug_fix"
    FEATURE = "feature"
    DEVOPS = "devops"
    DESIGN = "design"
    UNKNOWN = "unknown"


# What the issue and recommendation lists filter on.
KNOWN_CONTRIBUTION_TYPES = [c for c in ContributionType.choices if c[0] != ContributionType.UNKNOWN]


class Issue(models.Model):
    """An open GitHub issue of a pooled repository (FR-ISSUE-001), stored once and shared by
    every developer. The fetched set replaces the stored one on each refresh; analysis fields
    (FR-ISSUE-002 to 004) are recomputed with every fetch."""

    repository = models.ForeignKey(
        "repositories.Repository", on_delete=models.CASCADE, related_name="issues"
    )
    github_id = models.BigIntegerField(unique=True)
    number = models.PositiveIntegerField()

    # From GitHub. ``body`` is plain text, capped at ISSUE_BODY_MAX_CHARS.
    title = models.CharField(max_length=1024)
    body = models.TextField(blank=True)
    raw_labels = models.JSONField(default=list, blank=True)
    state = models.CharField(max_length=20, default="open")
    is_locked = models.BooleanField(default=False)
    has_assignee = models.BooleanField(default=False)
    github_type = models.CharField(max_length=100, blank=True, default="")
    # Opened by an owner, member or collaborator, as far as GitHub shows it. Never who.
    opened_by_project = models.BooleanField(default=False)
    comments = models.PositiveIntegerField(default=0)
    html_url = models.URLField(max_length=500)
    github_created_at = models.DateTimeField(null=True, blank=True)
    github_updated_at = models.DateTimeField(null=True, blank=True)

    # ContribFinder analysis, each with the evidence that decided it.
    labels = models.JSONField(default=list, blank=True)
    contribution_type = models.CharField(
        max_length=20, choices=ContributionType.choices, default=ContributionType.UNKNOWN
    )
    contribution_type_evidence = models.JSONField(default=dict, blank=True)
    difficulty = models.CharField(
        max_length=20, choices=Difficulty.choices, default=Difficulty.UNKNOWN
    )
    difficulty_evidence = models.JSONField(default=dict, blank=True)
    technologies = models.JSONField(default=list, blank=True)  # [{slug, source}]
    analyzed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["repository", "-github_updated_at", "number"]
        constraints = [
            models.UniqueConstraint(fields=["repository", "number"], name="unique_repo_issue")
        ]
        indexes = [models.Index(fields=["repository", "-github_updated_at"])]

    def __str__(self) -> str:
        return f"{self.repository_id}#{self.number}"


class RecommendedIssue(models.Model):
    """A relevant issue of a recommendation (FR-ISSUE-005). Rebuilt with its recommendation;
    ``score`` is internal ranking data and never serialized."""

    recommendation = models.ForeignKey(
        "recommendations.Recommendation",
        on_delete=models.CASCADE,
        related_name="recommended_issues",
    )
    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name="recommendations")
    rank = models.PositiveSmallIntegerField()
    score = models.FloatField()
    reasons = models.JSONField(default=list, blank=True)  # [{type, text, detail}]

    class Meta:
        ordering = ["recommendation", "rank"]
        constraints = [
            models.UniqueConstraint(
                fields=["recommendation", "issue"], name="unique_recommended_issue"
            ),
            models.CheckConstraint(
                condition=models.Q(rank__gte=1), name="recommended_issue_rank_positive"
            ),
        ]

    def __str__(self) -> str:
        return f"RecommendedIssue({self.issue_id} for {self.recommendation_id}, #{self.rank})"

    @property
    def open_pull_request_updated_at(self) -> datetime | None:
        """When an open pull request that says it closes the issue last changed; None when none
        was seen. Read through the recommendation, whose repository is already loaded."""
        return self._time_of(self.recommendation.repository.issue_pull_requests)

    @property
    def offered_at(self) -> datetime | None:
        """When somebody outside the project last offered to work on the issue; None when no
        offer was seen."""
        return self._time_of(self.recommendation.repository.issue_offers)

    def _time_of(self, times: dict[str, str] | None) -> datetime | None:
        """This issue's time in a repository's ``{issue number: ISO time}``."""
        seen = (times or {}).get(str(self.issue.number))
        return datetime.fromisoformat(seen) if seen else None
