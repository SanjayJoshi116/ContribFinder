"""Blind sheet for issues (spec: recommendation-evaluation "Blind issue sheet"; change
match-issues-by-content, design D5).

Compares the issues stored with a user's recommendations with those the running code would choose
from the same stored issues. Run it after changing a rule and before the next generation: until
then the stored ones are the old rules' choice. The judge sees no side; a key keeps it.
"""

from __future__ import annotations

import random
from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import datetime

from django.conf import settings

from developers.models import DeveloperProfile
from issues.models import Issue, RecommendedIssue
from repositories.models import Repository
from services.issues.analysis import IssueInput, analyze
from services.matching.features import DeveloperFeatures, load_developer
from services.matching.issues import load_issues, main_language, match_issues
from services.ranking.service import active_config

from .dataset import GRADES
from .sheet import SheetError, cell, graded_rows, sheet_text

BEFORE, NOW, BOTH = "only before", "only now", "both"
SIDES = (BEFORE, NOW, BOTH)
MAX_ROWS = 60
COLUMNS = ("issue", "title", "url", "grade", "note")
GUIDE = (
    "Judge each issue for the developer: would they start it?",
    "grade: 2 = fits well, 1 = could start it, 0 = would not start it, blank = not judged.",
)


@dataclass(frozen=True)
class IssueSheet:
    text: str  # CSV without the sides; write it with encoding="utf-8-sig"
    key: dict[str, str]  # "owner/name#12" -> side


def _chosen_now(profile: DeveloperProfile, dev: DeveloperFeatures, now: datetime) -> set[int]:
    """Issue ids the running code chooses in the recommended projects, analyzed in memory."""
    params = active_config().params.get("issues")
    repositories = Repository.objects.filter(recommendations__developer=profile).prefetch_related(
        "languages"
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


def _sample(sides: Mapping[str, set[int]], rng: random.Random) -> dict[int, str]:
    """Up to ``MAX_ROWS`` ids, evenly from the sides; a short side leaves its rows to others."""
    queues = {side: rng.sample(sorted(ids), len(ids)) for side, ids in sides.items()}
    picked: dict[int, str] = {}
    while len(picked) < MAX_ROWS and any(queues.values()):
        for side in SIDES:
            if queues[side] and len(picked) < MAX_ROWS:
                picked[queues[side].pop()] = side
    return picked


def write_issue_sheet(user_id: int, now: datetime, seed: int = 0) -> IssueSheet | None:
    """The sheet and its key; None when both sides chose the same issues."""
    profile = DeveloperProfile.objects.filter(user_id=user_id, analyzed_at__isnull=False).first()
    if profile is None:
        raise SheetError(f"User {user_id} has no analyzed developer profile.")
    before = set(
        RecommendedIssue.objects.filter(recommendation__developer=profile).values_list(
            "issue_id", flat=True
        )
    )
    dev = load_developer(profile)
    chosen = _chosen_now(profile, dev, now)
    if before == chosen:
        return None
    rng = random.Random(seed)  # noqa: S311 - a reproducible order, no secret
    picked = _sample({BEFORE: before - chosen, NOW: chosen - before, BOTH: before & chosen}, rng)
    issues = Issue.objects.select_related("repository").in_bulk(picked)
    order = sorted(picked)
    rng.shuffle(order)
    skills = sorted(s.name for s in dev.skills.values())
    key = {}
    rows = []
    for pk in order:
        issue = issues[pk]
        name = f"{issue.repository.full_name}#{issue.number}"
        key[name] = picked[pk]
        rows.append([name, cell(issue.title), issue.html_url, "", ""])
    guide = (f"technologies in the profile: {', '.join(skills)}", *GUIDE)
    return IssueSheet(sheet_text(guide, COLUMNS, rows), key)


def read_grades(text: str, key: Mapping[str, str]) -> dict[str, tuple[float, int]]:
    """``{side: (mean grade, graded issues)}`` of a filled sheet, sides without a grade left
    out. Raises ``SheetError`` naming the row for an issue not in ``key`` or a bad grade."""
    grades: dict[str, list[int]] = {}
    for line, name, grade in graded_rows(text, "issue"):
        if name not in key:
            raise SheetError(f"Row {line}: {name} is not in the key.")
        if not grade:
            continue
        if grade not in {str(g) for g in GRADES}:
            raise SheetError(f"Row {line}: grade {grade!r} is not 0, 1 or 2.")
        grades.setdefault(key[name], []).append(int(grade))
    return {side: (sum(g) / len(g), len(g)) for side in SIDES if (g := grades.get(side))}
