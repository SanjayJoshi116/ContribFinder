"""Blind sheet for projects a discovery would find in two ways (spec: recommendation-evaluation
"Blind project sheet"; change project-sheet). Changes neither the pool nor stored projects."""

from __future__ import annotations

import random
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime

from django.conf import settings

from accounts.models import User
from developers.models import DeveloperProfile, DeveloperSkill
from repositories.models import CandidateDiscovery, DiscoverySource, Repository
from repositories.queries import dismissed_by
from services.discovery.developer import github_login, owned_names
from services.discovery.filters import FilterConfig, prefilter, stored_result_not_code
from services.discovery.queries import PlannedQuery, QueryConfig, plan_queries
from services.discovery.service import discovery_input, stored_matches
from services.github.client import GitHubClient, GitHubRepo
from services.ranking.service import active_config
from services.repositories.lifecycle import SCORABLE

from .blind import BlindSheet, analyzed_profile, mix, skills_line
from .sheet import SheetError, cell, sheet_text

MAX_PER_SIDE = 40
MARGIN = 0.10  # what the designs of both discovery changes allow the new side to be lower
COLUMNS = ("repository", "url", "description", "language", "topics", "grade", "note")
GUIDE = (
    "Judge each project for the developer: would they want to contribute here?",
    "grade: 2 = highly relevant, 1 = relevant, 0 = not relevant, blank = not judged.",
)


@dataclass(frozen=True)
class Project:
    """The facts known of every project, also of one that is not stored: a column filled for one
    side only would give it away."""

    github_id: int
    full_name: str
    description: str
    language: str
    topics: tuple[str, ...]


@dataclass(frozen=True)
class Comparison:
    old: str
    new: str
    groups: Callable[[DeveloperProfile, datetime, int, random.Random], Groups]


type Groups = tuple[list[Project], list[Project]]  # old, new


def _project(repo: Repository | GitHubRepo, topics: Iterable[str]) -> Project:
    return Project(
        repo.github_id,
        repo.full_name,
        repo.description,
        repo.primary_language,
        tuple(sorted(topics)),
    )


def _stored(repositories: Iterable[Repository]) -> list[Project]:
    return [_project(repo, (t.topic for t in repo.topics.all())) for repo in repositories]


def _stored_groups(
    profile: DeveloperProfile, now: datetime, rows: int, rng: random.Random
) -> Groups:
    """Candidates another source found, and what the stored projects would add (the best ones).
    Both only from projects that can be recommended."""
    pooled = (
        CandidateDiscovery.objects.filter(
            candidate__developer=profile,
            candidate__repository__lifecycle__in=SCORABLE,
            candidate__repository__is_eligible=True,
        )
        .exclude(source=DiscoverySource.STORED_MATCH)
        .exclude(dismissed_by(profile.user_id, "candidate__repository"))
    )
    ids = sorted(set(pooled.values_list("candidate__repository_id", flat=True)))
    chosen = rng.sample(ids, min(rows, len(ids)))
    best = stored_matches(profile, active_config(), now, rows)
    repositories = Repository.objects.prefetch_related("topics")
    return (
        _stored(repositories.filter(pk__in=chosen)),
        _stored(repositories.filter(pk__in=best)),
    )


def _search(
    client: GitHubClient, plan: Sequence[PlannedQuery], user: User, now: datetime
) -> dict[int, GitHubRepo]:
    """What the queries find and a discovery would keep. Stores nothing."""
    cfg = FilterConfig.from_settings()
    owned, login = owned_names(user), github_login(user)
    found: dict[int, GitHubRepo] = {}
    for query in plan:
        results, incomplete = client.search_repositories(
            query.q, settings.DISCOVERY_RESULTS_PER_QUERY
        )
        if incomplete:
            raise SheetError(f"GitHub answered the search {query.key} only in part. Try later.")
        for gh in results:
            if prefilter(gh, login=login, owned=owned, now=now, cfg=cfg) is None:
                found.setdefault(gh.github_id, gh)
    stored = Repository.objects.in_bulk(found, field_name="github_id")
    return {
        pk: gh
        for pk, gh in found.items()
        if pk not in stored or not stored_result_not_code(gh, stored[pk], cfg)
    }


def _ceiling_groups(
    profile: DeveloperProfile, now: datetime, rows: int, rng: random.Random
) -> Groups:
    """Finds of the queries with a lowered star ceiling, asked with the full and the lowered one."""
    given, cfg = discovery_input(profile, now), QueryConfig.from_settings()
    plans = zip(
        plan_queries(given, replace(cfg, lowering=False)), plan_queries(given, cfg), strict=True
    )
    pairs = [(full, lowered) for full, lowered in plans if lowered.lowered]
    if not pairs:
        return [], []
    with GitHubClient.for_user(profile.user) as client:
        old = _search(client, [full for full, _ in pairs], profile.user, now)
        new = _search(client, [lowered for _, lowered in pairs], profile.user, now)
    both = old.keys() & new.keys()

    def sample(found: dict[int, GitHubRepo]) -> list[Project]:
        ids = sorted(found.keys() - both)
        chosen = rng.sample(ids, min(rows, len(ids)))
        return [_project(found[pk], found[pk].topics) for pk in chosen]

    return sample(old), sample(new)


COMPARISONS = {
    "stored": Comparison("found by searches", "already stored", _stored_groups),
    "ceilings": Comparison("full star ceiling", "lowered star ceiling", _ceiling_groups),
}


def write_project_sheet(
    user_id: int,
    comparison: str,
    now: datetime,
    *,
    rows: int = 20,
    seed: int = 0,
) -> BlindSheet:
    """The sheet and its key; the key is empty when a side has no project."""
    profile = analyzed_profile(user_id)
    chosen = COMPARISONS[comparison]
    rng = random.Random(seed)  # noqa: S311 - a reproducible choice, no secret
    old, new = chosen.groups(profile, now, rows, rng)
    projects = {project.github_id: project for project in (*old, *new)}
    sides = {chosen.old: [p.github_id for p in old], chosen.new: [p.github_id for p in new]}
    picked = mix(sides, 2 * rows, seed) if old and new else {}
    key = {}
    lines = []
    for pk, side in picked.items():
        project = projects[pk]
        key[project.full_name] = side
        lines.append(
            [
                project.full_name,
                f"https://github.com/{project.full_name}",
                cell(project.description),
                cell(project.language),
                cell("; ".join(project.topics)),
                "",
                "",
            ]
        )
    skills = DeveloperSkill.objects.filter(profile=profile).values_list("skill__name", flat=True)
    return BlindSheet(sheet_text((skills_line(skills), *GUIDE), COLUMNS, lines), key)


def relevant(grades: Iterable[int]) -> list[int]:
    return [int(grade >= 1) for grade in grades]


def margin_met(old: Sequence[int], new: Sequence[int]) -> bool:
    """Whether the share of relevant projects is at most ``MARGIN`` lower on the new side.
    Rounded, so that exactly the margin counts as met."""
    return round(sum(new) / len(new) - sum(old) / len(old) + MARGIN, 9) >= 0
