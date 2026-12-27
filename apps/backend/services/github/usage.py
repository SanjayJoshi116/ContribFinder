"""How many GitHub requests a job sends (spec: github-data-sync "GitHub usage recorded per job").
Counts only: never a token, a name or a path."""

from __future__ import annotations

import logging
import threading
from collections import Counter
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from typing import Any

from django.db import DatabaseError

from jobs.models import SyncJob
from services.errors import JobCancelled
from services.job_guard import merge_metadata

logger = logging.getLogger(__name__)

METADATA_KEY = "github_usage"
# ``own`` and ``shared``: the response cache a request belongs to (the user's or the public one).
COUNTS = (
    "requests",
    "own_conditional",
    "own_unchanged",
    "shared_conditional",
    "shared_unchanged",
    "repeats",
    "rate_limited",
)


class GitHubUsage:
    """Shared by a job's clients, which may run in several threads."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counts: Counter[str] = Counter()
        self._remaining: dict[str, int] = {}

    def count(self, name: str) -> None:
        with self._lock:
            self._counts[name] += 1

    def saw_quota(self, headers: Mapping[str, str]) -> None:
        """Keep the lowest remaining quota per kind of limit (``core``, ``search``)."""
        kind = headers.get("X-RateLimit-Resource", "")
        remaining = headers.get("X-RateLimit-Remaining", "")
        if kind and remaining.isdecimal():
            with self._lock:
                value = int(remaining)
                self._remaining[kind] = min(value, self._remaining.get(kind, value))

    def added_to(self, earlier: Mapping[str, Any]) -> dict[str, Any]:
        """These numbers plus those of the job's earlier attempts."""
        with self._lock:
            remaining = dict(earlier.get("remaining", {}))
            for kind, value in self._remaining.items():
                remaining[kind] = min(value, remaining.get(kind, value))
            counts = {name: earlier.get(name, 0) + self._counts[name] for name in COUNTS}
        return {**counts, "remaining": remaining}


@contextmanager
def recorded_usage(job: SyncJob) -> Iterator[GitHubUsage]:
    """A counter whose numbers are stored on the job at the end, also after an error. Storing them
    never changes the job's outcome; a cancelled or reclaimed job stores nothing."""
    usage = GitHubUsage()
    try:
        yield usage
    finally:
        try:
            merge_metadata(job, {METADATA_KEY: usage.added_to(job.metadata.get(METADATA_KEY, {}))})
        except JobCancelled:
            pass
        except DatabaseError as exc:
            logger.warning("GitHub usage of job %s not stored: %s", job.pk, type(exc).__name__)
