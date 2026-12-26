"""Analyzing several repositories for one user's job (discovery, keyword search)."""

from __future__ import annotations

import queue
import threading
from collections.abc import Callable, Iterator
from datetime import datetime, timedelta

from django.conf import settings
from django.db import connections

from accounts.models import User
from repositories.models import Lifecycle, Repository
from services.github.client import PUBLIC_SCOPE, GitHubClient
from services.job_guard import stale_before

from .analysis import RepositoryAnalysisService
from .lifecycle import IN_PROGRESS
from .staleness import stale_parts

ClientFactory = Callable[..., GitHubClient]


def needs_analysis(repo: Repository, now: datetime) -> bool:
    if repo.lifecycle in IN_PROGRESS:
        # Another run holds it, and it counts as awaiting analysis, unless that worker died:
        # the backlog takes over abandoned claims only for pooled repositories.
        return repo.claimed_at is None or repo.claimed_at < stale_before(now)
    if repo.lifecycle in (Lifecycle.DISCOVERED, Lifecycle.STALE):
        return True
    if repo.lifecycle == Lifecycle.FAILED:
        retry_after = timedelta(hours=settings.REPO_FAILED_RETRY_HOURS)
        return repo.lifecycle_changed_at < now - retry_after
    return bool(stale_parts(repo, now))


def analyze_batch(
    repo_ids: list[int],
    *,
    user: User,
    client_factory: ClientFactory,
    check_cancelled: Callable[[], None],
    now: datetime,
) -> Iterator[tuple[int, str]]:
    """Analyze repositories, yielding ``(repo_id, outcome)`` as each finishes. Runs
    ``DISCOVERY_ANALYSIS_CONCURRENCY`` threads, each with its own GitHub client and database
    connection; a single worker runs in the caller's (the job's) thread, which also records
    progress. Kept low: GitHub asks for a user's requests to be mostly serial, and concurrency
    trips secondary rate limits."""
    if not repo_ids:
        return
    workers = min(settings.DISCOVERY_ANALYSIS_CONCURRENCY, len(repo_ids))
    if workers <= 1:
        with client_factory(user, cache_scope=PUBLIC_SCOPE) as client:
            service = RepositoryAnalysisService(client, check_cancelled=check_cancelled, now=now)
            for repo_id in repo_ids:
                check_cancelled()
                yield repo_id, service.run(repo_id)
        return

    todo: queue.SimpleQueue[int] = queue.SimpleQueue()
    for repo_id in repo_ids:
        todo.put(repo_id)
    results: queue.SimpleQueue[tuple[int, str] | BaseException] = queue.SimpleQueue()
    stop = threading.Event()

    def work() -> None:
        try:
            with client_factory(user, cache_scope=PUBLIC_SCOPE) as own_client:
                service = RepositoryAnalysisService(
                    own_client, check_cancelled=check_cancelled, now=now
                )
                while not stop.is_set():
                    try:
                        repo_id = todo.get_nowait()
                    except queue.Empty:
                        return
                    check_cancelled()
                    results.put((repo_id, service.run(repo_id)))
        except BaseException as exc:  # handed to the job's thread, which re-raises it
            stop.set()
            results.put(exc)
        finally:
            connections.close_all()

    threads = [
        threading.Thread(target=work, name=f"repository-analysis-{i}", daemon=True)
        for i in range(workers)
    ]
    for thread in threads:
        thread.start()
    error: BaseException | None = None
    try:
        while any(t.is_alive() for t in threads) or not results.empty():
            try:
                item = results.get(timeout=1)
            except queue.Empty:
                continue
            if isinstance(item, BaseException):
                error = error or item  # the others finish their current repository
            else:
                yield item
    finally:
        stop.set()
        for thread in threads:
            thread.join()
    if error is not None:
        raise error
