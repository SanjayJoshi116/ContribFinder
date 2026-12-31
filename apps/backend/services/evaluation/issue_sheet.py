"""Blind sheet for issues (spec: recommendation-evaluation "Blind issue sheet"; changes
match-issues-by-content, design D5, and blind-sheets-that-decide).

Compares the issues stored with a user's recommendations with those the running code would choose
from the same stored issues. Run it after changing a rule and before the next generation: until
then the stored ones are the old rules' choice. The judge sees no side; a key keeps it.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from django.conf import settings
from django.db.models import F, Q

from developers.models import DeveloperProfile
from issues.models import Issue, RecommendedIssue
from recommendations.models import Recommendation
from repositories.models import Repository
from services.issues.analysis import IssueInput, analyze
from services.matching.features import DeveloperFeatures, load_developer
from services.matching.issues import load_issues, main_language, match_issues
from services.ranking.service import active_config

from .blind import BlindSheet, analyzed_profile, mix, skills_line
from .sheet import cell, sheet_text

BEFORE, NOW = "only before", "only now"
SIDES = (BEFORE, NOW)
MAX_ROWS = 60
COLUMNS = ("issue", "title", "url", "grade", "note")
GUIDE = (
    "Judge each issue for the developer: would they start it?",
    "grade: 2 = fits well, 1 = could start it, 0 = would not start it, blank = not judged.",
)


@dataclass(frozen=True)
class IssueSheet(BlindSheet):
    left_out: int = 0  # projects whose issues changed since the recommendations were made


def _changed(profile: DeveloperProfile, now: datetime) -> set[int]:
    """Recommended repositories whose issues are not those the stored choice was made from. Left
    out whole: when an issue was closed, another one of its project moves up (design D3)."""
    gone = RecommendedIssue.objects.filter(
        Q(issue__is_locked=True)
        | Q(issue__has_assignee=True)
        | ~Q(issue__state="open")
        | Q(issue__github_updated_at__lt=now - timedelta(days=settings.ISSUE_MAX_AGE_DAYS)),
        recommendation__developer=profile,
    ).values_list("recommendation__repository_id", flat=True)
    # A closed issue is deleted by the next refresh, which analyzes the others again.
    analyzed = Recommendation.objects.filter(
        developer=profile, repository__issues__analyzed_at__gt=F("generated_at")
    ).values_list("repository_id", flat=True)
    return {*gone, *analyzed}


def _chosen_now(
    profile: DeveloperProfile, dev: DeveloperFeatures, now: datetime, left_out: set[int]
) -> set[int]:
    """Issue ids the running code chooses in the recommended projects, analyzed in memory."""
    params = active_config().params.get("issues")
    repositories = (
        Repository.objects.filter(recommendations__developer=profile)
        .exclude(pk__in=left_out)
        .prefetch_related("languages")
    )
    eligible = load_issues([repo.pk for repo in repositories], now, settings.ISSUE_MAX_AGE_DAYS)
    rows = Issue.objects.in_bulk([i.id for found in eligible.values() for i in found])
    chosen: set[int] = set()
    for repo in repositories:
        fresh = []
        for feature in eligible.get(repo.pk, []):
            row = rows[feature.id]
            result = analyze(
                IssueInput(row.title, row.body, row.raw_labels, row.comments),
                settings.ISSUE_DIFFICULTY,
            )
            fresh.append(
                replace(
                    feature,
                    labels=tuple(result.labels),
                    contribution_type=result.contribution_type,
                    difficulty=result.difficulty,
                    technologies=tuple(t["slug"] for t in result.technologies),
                )
            )
        main = main_language([(lang.language, lang.bytes) for lang in repo.languages.all()])
        match = match_issues(fresh, dev, params, main)
        chosen.update(m.issue.id for m in match.issues)
    return chosen


def write_issue_sheet(user_id: int, now: datetime, seed: int = 0) -> IssueSheet:
    """The sheet and its key, empty when no issue is left that only one side chose."""
    profile = analyzed_profile(user_id)
    left_out = _changed(profile, now)
    before = set(
        RecommendedIssue.objects.filter(recommendation__developer=profile)
        .exclude(recommendation__repository_id__in=left_out)
        .values_list("issue_id", flat=True)
    )
    dev = load_developer(profile)
    chosen = _chosen_now(profile, dev, now, left_out)
    picked = mix({BEFORE: list(before - chosen), NOW: list(chosen - before)}, MAX_ROWS, seed)
    issues = Issue.objects.select_related("repository").in_bulk(picked)
    key = {}
    rows = []
    for pk, side in picked.items():
        issue = issues[pk]
        name = f"{issue.repository.full_name}#{issue.number}"
        key[name] = side
        rows.append([name, cell(issue.title), issue.html_url, "", ""])
    guide = (skills_line(s.name for s in dev.skills.values()), *GUIDE)
    return IssueSheet(sheet_text(guide, COLUMNS, rows), key, len(left_out))
