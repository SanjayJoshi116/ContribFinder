"""What finished jobs cost in GitHub requests, per job type (spec: github-data-sync "GitHub usage
report"). ``load`` is the one query and reads only the usage key; ``build`` is pure. Aggregates
only: never a user, a job or a repository."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from datetime import datetime
from statistics import median
from typing import Any

from jobs.models import SyncJob
from services.evaluation.metrics import PLACES
from services.jobs import finished_jobs

from .usage import METADATA_KEY

JOB_TYPES = (
    SyncJob.JobType.GITHUB_PROFILE_SYNC,
    SyncJob.JobType.REPOSITORY_DISCOVERY,
    SyncJob.JobType.KEYWORD_SEARCH,
)

Usage = Mapping[str, Any]


def load(since: datetime | None) -> list[tuple[str, Usage | None]]:
    """``(job type, usage)`` of every finished job in the window."""
    jobs = finished_jobs(JOB_TYPES, since)
    return list(jobs.values_list("job_type", f"metadata__{METADATA_KEY}"))


def build(rows: Iterable[tuple[str, Usage | None]]) -> dict[str, dict[str, Any]]:
    """Per job type that has finished jobs, in pipeline order."""
    found = list(rows)
    report = {}
    for job_type in JOB_TYPES:
        usages = [usage for kind, usage in found if kind == job_type]
        if usages:
            recorded = [usage for usage in usages if usage]
            report[job_type.value] = {
                "jobs": len(recorded),
                "jobs_without_usage": len(usages) - len(recorded),
                **(_figures(recorded) if recorded else {}),
            }
    return report


def _figures(usages: list[Usage]) -> dict[str, Any]:
    def total(name: str) -> int:
        return sum(usage[name] for usage in usages)

    def share(cache: str) -> float | None:
        conditional = total(f"{cache}_conditional")
        return round(total(f"{cache}_unchanged") / conditional, PLACES) if conditional else None

    requests = sorted(usage["requests"] for usage in usages)
    lowest: dict[str, int] = {}
    for usage in usages:
        for kind, value in usage["remaining"].items():
            lowest[kind] = min(value, lowest.get(kind, value))
    return {
        "requests_median": median(requests),
        "requests_p90": requests[math.ceil(0.9 * len(requests)) - 1],
        "requests_max": requests[-1],
        "requests_total": sum(requests),
        "own_unchanged_share": share("own"),
        "shared_unchanged_share": share("shared"),
        "repeats": total("repeats"),
        "rate_limited_requests": total("rate_limited"),
        "rate_limited_jobs": sum(1 for usage in usages if usage["rate_limited"]),
        "lowest_remaining": dict(sorted(lowest.items())),
    }
