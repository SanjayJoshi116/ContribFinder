"""Storing normalized GitHub repository data (shared by the profile sync, discovery and
repository analysis). Callers own the transaction. Rows are never deleted here: a repository
whose name another GitHub ID now has gives the name up (``lifecycle.release_name``), and its
refresh is queued once the caller commits (``backlog.queue_released``)."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import datetime
from typing import Any

from django.conf import settings
from django.db.models import Q
from django.db.models.functions import Upper
from django.utils import timezone

from repositories.models import (
    Repository,
    RepositoryDependency,
    RepositoryLanguage,
    RepositoryTopic,
)
from services.profiling.manifests import choose_manifests, is_manifest, parse_manifest
from services.repositories.backlog import queue_released
from services.repositories.lifecycle import release_name

from .client import ContentEntry, GitHubClient, GitHubRepo
from .errors import GitHubNotFound, GitHubResponseTooLarge


def lock_for_upsert(repos: Sequence[GitHubRepo]) -> None:
    """Lock, in GitHub ID order (the order of every bulk repository lock), the stored rows of
    ``repos`` and the rows holding their names (``release_name`` renames those). A caller
    storing several repositories calls it once first, so no upsert later locks a holder after a
    higher row the transaction already holds."""
    if not repos:
        return
    rows = Repository.objects.alias(upper_name=Upper("full_name")).filter(
        Q(github_id__in=[r.github_id for r in repos])
        | Q(upper_name__in={r.full_name.upper() for r in repos})
    )
    list(rows.select_for_update().order_by("github_id").values_list("pk", flat=True))


def upsert_repository(gh: GitHubRepo, now: Any, *, metadata_fetched: bool = True) -> Repository:
    """Store ``gh`` by GitHub ID. ``metadata_fetched=False`` (a search result, which carries
    no languages) updates the fields but not ``synced_at`` of an existing row, so its metadata
    still goes stale on schedule. Locks its row and the name's holders first, in GitHub ID
    order (``lock_for_upsert``)."""
    lock_for_upsert([gh])
    # Another repository that had this name (renamed away, or deleted and recreated) keeps its
    # row and links; its next analysis finds it by GitHub ID.
    # Stamped with the wall clock: ``now`` may be a long job's reference time.
    queue_released(release_name(gh.full_name, gh.github_id), timezone.now())
    fields: dict[str, Any] = {
        "owner_login": gh.owner_login,
        "name": gh.name,
        "full_name": gh.full_name,
        "description": gh.description,
        "html_url": gh.html_url,
        "default_branch": gh.default_branch,
        "stars": gh.stars,
        "forks": gh.forks,
        "open_issues": gh.open_issues,
        "primary_language": gh.primary_language,
        "license_spdx": gh.license_spdx,
        "is_fork": gh.is_fork,
        "is_archived": gh.is_archived,
        "github_created_at": gh.created_at,
        "github_updated_at": gh.updated_at,
        "pushed_at": gh.pushed_at,
    }
    fetched = {"synced_at": now}
    repo, _ = Repository.objects.update_or_create(
        github_id=gh.github_id,
        defaults=fields | fetched if metadata_fetched else fields,
        create_defaults=fields | fetched,
    )
    return repo


def store_search_results(repos: Sequence[GitHubRepo], now: Any) -> dict[int, Repository]:
    """Store what a search found, by GitHub ID. In that order, after locking the batch: concurrent
    runs storing overlapping results lock the shared rows (and the rows holding their names) in
    the same order and never deadlock."""
    lock_for_upsert(repos)
    stored = {}
    for gh in sorted(repos, key=lambda r: r.github_id):
        # A search result carries no languages: it is not a metadata fetch.
        repo = stored[gh.github_id] = upsert_repository(gh, now, metadata_fetched=False)
        replace_topics(repo.pk, gh.topics)
    return stored


def lock_repository(repo: Repository) -> None:
    """Hold the repository row for a ``replace_*`` when nothing holds it yet (``upsert_repository``
    and the analysis' claim already do): two writers never interleave delete and insert
    (GHS-2)."""
    list(Repository.objects.select_for_update().filter(pk=repo.pk).values_list("pk"))


def replace_languages(repo: Repository, languages: dict[str, int]) -> None:
    """Callers hold the repository row lock (``lock_repository``, or ``upsert_repository`` in
    the same transaction)."""
    RepositoryLanguage.objects.filter(repository=repo).delete()
    RepositoryLanguage.objects.bulk_create(
        RepositoryLanguage(repository=repo, language=lang, bytes=count)
        for lang, count in languages.items()
    )


def replace_topics(repo_pk: int, topics: Iterable[str]) -> None:
    RepositoryTopic.objects.filter(repository_id=repo_pk).delete()
    RepositoryTopic.objects.bulk_create(
        RepositoryTopic(repository_id=repo_pk, topic=topic) for topic in dict.fromkeys(topics)
    )


def read_manifests(
    client: GitHubClient, full_name: str, entries: Sequence[ContentEntry] | None = None
) -> dict[tuple[str, str], str]:
    """``{(ecosystem, name): manifest path}`` from the repository's root manifests.
    ``entries`` is the root listing when the caller already has it."""
    root = client.list_root_contents(full_name) if entries is None else entries
    paths = [
        entry.name
        for entry in root
        if entry.type == "file"
        and is_manifest(entry.name)
        and entry.size <= settings.GITHUB_MANIFEST_MAX_BYTES
    ]
    return _read_dependencies(client, full_name, paths)


def read_all_manifests(client: GitHubClient, full_name: str) -> dict[tuple[str, str], str]:
    """``read_manifests``, also from folders below the root. The root only when GitHub cannot
    list the whole repository."""
    try:
        files = client.list_files(full_name)
    except (GitHubNotFound, GitHubResponseTooLarge):
        files = None
    if files is None:
        return read_manifests(client, full_name)
    paths = choose_manifests(
        ((file.path, file.size) for file in files),
        max_files=settings.GITHUB_MANIFEST_MAX_FILES,
        max_bytes=settings.GITHUB_MANIFEST_MAX_BYTES,
        excluded_dirs=settings.GITHUB_MANIFEST_EXCLUDED_DIRS,
    )
    return _read_dependencies(client, full_name, paths)


def _read_dependencies(
    client: GitHubClient, full_name: str, paths: Iterable[str]
) -> dict[tuple[str, str], str]:
    found: dict[tuple[str, str], str] = {}
    for path in paths:
        try:
            text = client.get_file(full_name, path)
        except GitHubNotFound:
            continue  # removed between listing and fetching
        for dep in parse_manifest(path.rsplit("/", 1)[-1], text):
            found.setdefault((dep.ecosystem, dep.name), path)
    return found


def replace_dependencies(
    repo: Repository,
    dependencies: dict[tuple[str, str], str],
    *,
    manifests_read_at: datetime | None = None,
) -> None:
    """Callers hold the repository row lock, as for ``replace_languages``. ``manifests_read_at``:
    when the whole repository was read; None for its root only."""
    Repository.objects.filter(pk=repo.pk).update(manifests_read_at=manifests_read_at)
    RepositoryDependency.objects.filter(repository=repo).delete()
    RepositoryDependency.objects.bulk_create(
        RepositoryDependency(repository=repo, ecosystem=eco, name=name, manifest_path=path)
        for (eco, name), path in dependencies.items()
    )
