"""GitHub profile sync (design D2): ordered, resumable steps persisted on the SyncJob.

Steps already ``done``/``not_found``/``skipped`` are skipped on retry, and the languages,
dependencies and contributions steps record per-repository progress, so a retried job never
re-fetches completed work. The job is re-checked for cancellation before each step and each
per-repository request. The final ``analysis`` step builds the developer profile from the
stored data without calling GitHub (Phase 3).

Languages, dependencies and contributions are optional: when GitHub fails one of them for good,
it and the later ones are skipped (``metadata["unfinished"]``) and the profile is built from
what is stored.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable, Mapping
from datetime import UTC, datetime, timedelta
from functools import partial
from typing import Any

from django.conf import settings
from django.db.models import F, QuerySet
from django.utils import timezone

from accounts.models import User
from github.models import GitHubAccount, GitHubProfile
from jobs.models import SyncJob
from repositories.models import (
    Repository,
    UserRepository,
)
from repositories.queries import owned_by
from services.job_guard import heartbeat, job_write, merge_metadata, save_progress
from services.profiling.analysis import ProfileAnalysisService
from services.profiling.file_languages import file_kind

from .client import GitHubClient, GitHubRepo, GitHubUser, PullRequestRef, PushRef, parse_dt
from .errors import (
    GitHubAuthError,
    GitHubClientError,
    GitHubError,
    GitHubForbidden,
    GitHubNotFound,
    GitHubUnavailableForLegalReasons,
)
from .retry import Fail, decide_for_job
from .storage import (
    lock_for_upsert,
    lock_repository,
    read_all_manifests,
    replace_dependencies,
    replace_languages,
    replace_topics,
    upsert_repository,
)
from .text import cut_bytes
from .usage import recorded_usage

logger = logging.getLogger(__name__)

Step = SyncJob.StepState
STEPS = (
    "profile",
    "readme",
    "repositories",
    "languages",
    "topics",
    "dependencies",
    "contributions",
    "analysis",
)
NEVER = datetime(1970, 1, 1, tzinfo=UTC)
OPTIONAL_STEPS = ("languages", "dependencies", "contributions")
# A single repository we may not read (404, a 403 that is not a rate limit, other 4xx) is
# skipped; rate limits and transient errors still go through the job's retry policy.
SKIPPABLE = (GitHubNotFound, GitHubForbidden, GitHubClientError)
FINISHED = {Step.DONE, Step.NOT_FOUND, Step.SKIPPED}


def initial_steps() -> dict[str, str]:
    return dict.fromkeys(STEPS, Step.PENDING)


class GitHubSyncService:
    def __init__(
        self,
        job: SyncJob,
        client_factory: Callable[..., GitHubClient] = GitHubClient.for_user,
    ) -> None:
        self.job = job
        self.user: User = job.user
        self._client_factory = client_factory

    def run(self) -> None:
        with (
            recorded_usage(self.job) as usage,
            self._client_factory(self.user, usage=usage) as client,
        ):
            for step in STEPS:
                if self.job.steps.get(step) in FINISHED:
                    continue
                unfinished = self.job.metadata.get("unfinished")
                if unfinished and step in OPTIONAL_STEPS:
                    # GitHub refused for good or for long: ask nothing more in this sync.
                    self._leave_unfinished(step, next(iter(unfinished.values())))
                    continue
                self._set_step(step, Step.RUNNING)  # raises JobCancelled unless RUNNING
                try:
                    outcome = getattr(self, f"_step_{step}")(client)
                except Exception as exc:
                    if step in OPTIONAL_STEPS and (code := self._gives_up(exc)):
                        self._leave_unfinished(step, code)
                        continue
                    self._set_step(step, Step.FAILED)
                    raise
                self._set_step(step, outcome)

    # --- steps --------------------------------------------------------------------

    def _step_profile(self, client: GitHubClient) -> str:
        gh = client.get_authenticated_user()
        with job_write(self.job):
            self._store_profile(gh)
        return Step.DONE

    def _store_profile(self, gh: GitHubUser) -> None:
        GitHubProfile.objects.update_or_create(
            user=self.user,
            defaults={
                "github_id": gh.github_id,
                "login": gh.login,
                "name": gh.name,
                "bio": gh.bio,
                "avatar_url": gh.avatar_url,
                "public_repos": gh.public_repos,
                "github_created_at": gh.created_at,
                "synced_at": timezone.now(),
            },
        )
        # /auth/me serves the account's login and avatar: keep them in step with GitHub. A
        # filter-update, so an account deleted meanwhile (disconnect) is not recreated.
        GitHubAccount.objects.filter(user=self.user).update(
            username=gh.login, avatar_url=gh.avatar_url
        )

    def _step_readme(self, client: GitHubClient) -> str:
        profile = self._profile()
        try:
            content = client.get_profile_readme(profile.login)
        except SKIPPABLE:
            return Step.SKIPPED  # blocked or unreadable now: keep the README we stored before
        profile.has_profile_readme = content is not None
        profile.profile_readme = cut_bytes(content or "", settings.REPO_README_MAX_BYTES)
        with job_write(self.job):
            profile.save(update_fields=["has_profile_readme", "profile_readme"])
        return Step.DONE if content is not None else Step.NOT_FOUND

    def _step_repositories(self, client: GitHubClient) -> str:
        login = self._profile().login
        repos, truncated = client.list_owned_repositories(login)
        owned = [r for r in repos if r.owner_login.lower() == login.lower()]
        owned.sort(key=lambda r: r.pushed_at or NEVER, reverse=True)
        cap = settings.GITHUB_SYNC_MAX_REPOS
        # Chosen by push time, stored in GitHub ID order: the order of every bulk lock on
        # shared repository rows, so a sync never deadlocks with discovery (GHS-1).
        selected = sorted(owned[:cap], key=lambda r: r.github_id)

        now = timezone.now()
        with job_write(self.job):
            lock_for_upsert(selected)  # name holders too, before any upsert
            stored = [upsert_repository(r, now) for r in selected]
            # Topics come with the listing: stored with their rows, so no later step can find
            # a row deleted or re-pointed meanwhile.
            for repo, r in zip(stored, selected, strict=True):
                replace_topics(repo.pk, list(r.topics))
            keep = {repo.pk for repo in stored}
            links = UserRepository.objects.filter(
                user=self.user, relation=UserRepository.Relation.OWNER
            )
            links.exclude(repository_id__in=keep).delete()
            existing = set(links.values_list("repository_id", flat=True))
            UserRepository.objects.bulk_create(
                UserRepository(user=self.user, repository_id=pk) for pk in keep - existing
            )

        merge_metadata(
            self.job,
            {
                "repos_total": len(owned),
                "repos_capped": len(owned) > cap,
                "repos_truncated": truncated,
                "repo_ids": [repo.pk for repo in stored],
                "languages_done": [],
                "languages_skipped": [],
                "unfinished": {},
            },
        )
        return Step.DONE

    def _step_languages(self, client: GitHubClient) -> str:
        done: list[int] = list(self.job.metadata.get("languages_done", []))
        skipped: list[int] = list(self.job.metadata.get("languages_skipped", []))
        repos = Repository.objects.filter(pk__in=self.job.metadata.get("repo_ids", []))
        for repo in repos.order_by("-pushed_at"):
            if repo.pk in done:
                continue
            self._check_cancelled()
            languages: dict[str, int] | None
            try:
                languages = client.get_languages(repo.full_name)
            except GitHubNotFound:
                languages = {}  # deleted between listing and now: nothing to record
            except SKIPPABLE:
                languages = None  # blocked (403, 451) or unreadable: keep what we knew
            with job_write(self.job):
                if languages is None:
                    skipped.append(repo.pk)
                else:
                    lock_repository(repo)
                    replace_languages(repo, languages)
                done.append(repo.pk)
                merge_metadata(self.job, {"languages_done": done, "languages_skipped": skipped})
        return Step.DONE

    def _step_topics(self, client: GitHubClient) -> str:
        return Step.DONE  # stored by the repositories step; kept as a step for the progress UI

    def _step_dependencies(self, client: GitHubClient) -> str:
        done: list[int] = list(self.job.metadata.get("dependencies_done", []))
        skipped: list[int] = list(self.job.metadata.get("dependencies_skipped", []))
        ids: list[int] | None = self.job.metadata.get("dependencies_ids")
        if ids is None:
            # Chosen once: a retry reads the same set, whatever was pushed since (GHS-9).
            candidates = Repository.objects.filter(
                pk__in=self.job.metadata.get("repo_ids", []), is_fork=False
            ).order_by(F("pushed_at").desc(nulls_last=True), "pk")
            cap = settings.GITHUB_MANIFEST_MAX_REPOS
            total = candidates.count()
            ids = list(candidates.values_list("pk", flat=True)[:cap])
            merge_metadata(
                self.job,
                {
                    "dependencies_ids": ids,
                    "dependencies_total": total,
                    "dependencies_capped": total > cap,
                },
            )
        repos = Repository.objects.in_bulk([pk for pk in ids if pk not in done])
        for repo in (repos[pk] for pk in ids if pk in repos):  # chosen order; deleted ones gone
            self._check_cancelled()
            now = timezone.now()  # before reading: a later push is read next time
            dependencies = None
            if not _manifests_unchanged(repo, now):
                try:
                    dependencies = read_all_manifests(client, repo.full_name)
                except SKIPPABLE:
                    skipped.append(repo.pk)  # unreadable right now: keep what we knew
            if dependencies is not None:
                with job_write(self.job):
                    lock_repository(repo)
                    replace_dependencies(repo, dependencies, manifests_read_at=now)
            done.append(repo.pk)
            merge_metadata(self.job, {"dependencies_done": done, "dependencies_skipped": skipped})
        return Step.DONE

    def _step_contributions(self, client: GitHubClient) -> str:
        login = self._profile().login
        plan: list[dict[str, Any]] | None = self.job.metadata.get("contrib_plan")
        if plan is None:
            try:
                prs, prs_truncated, prs_incomplete = client.search_merged_pull_requests(login)
            except SKIPPABLE:
                return Step.SKIPPED  # GitHub won't search this user; keep previous links
            try:
                pushes = client.list_public_pushes(login)
            except SKIPPABLE:
                pushes = []  # unknown, not none: stored pushes are kept anyway
            plan, total = self._plan_contributions(login, prs, pushes)
            merge_metadata(
                self.job,
                {
                    "contrib_plan": plan,
                    "contrib_done": {},
                    "contrib_repos_total": total,
                    "contrib_capped": total > settings.GITHUB_CONTRIB_MAX_REPOS,
                    "contrib_prs_truncated": prs_truncated,
                    "contrib_prs_incomplete": prs_incomplete,
                },
            )

        # full name → stored repository pk, or None when it could not (or must not) be stored
        done: dict[str, int | None] = dict(self.job.metadata.get("contrib_done", {}))
        # names observed but unreadable this time (403, 451, ...): their links are kept (GHS-6)
        skipped: list[str] = list(self.job.metadata.get("contrib_skipped", []))
        for item in plan:
            name = item["full_name"]
            if name in done:
                continue
            self._check_cancelled()
            try:
                done[name] = self._store_contributed_repository(
                    client, partial(client.get_repository, name), login
                )
            except SKIPPABLE:
                done[name] = None
                skipped.append(name)
            merge_metadata(self.job, {"contrib_done": done, "contrib_skipped": skipped})

        by_pk = _merge_by_repository(plan, done)
        links = UserRepository.objects.filter(
            user=self.user, relation=UserRepository.Relation.CONTRIBUTOR
        )
        known = {link.repository_id: link for link in links.select_related("repository")}
        # Pull requests outside the plan are unknown, not gone, when a limit or a search
        # that timed out cut the list off.
        truncated = self.job.metadata["contrib_prs_truncated"]
        cut_off = truncated or self.job.metadata["contrib_capped"]
        outside = [link for pk, link in known.items() if pk not in by_pk]
        kept, removed = _keep_or_remove(outside, done, skipped, cut_off=cut_off)
        removed += self._check_kept(client, kept, login)

        with job_write(self.job):
            links.filter(repository_id__in=removed).delete()
            if not cut_off:  # the search is complete: it found no pull request in these
                links.filter(repository_id__in=[link.repository_id for link in kept]).update(
                    merged_pr_count=0, merged_pr_files={}
                )
            for pk, item in by_pk.items():
                pr_count, push_count = item["prs"], item["pushes"]
                last = parse_dt(item["last"])
                files: dict[str, list[str] | None] = {}
                if stored := known.get(pk):
                    files = stored.merged_pr_files
                    # A plan from before the numbers were kept has none: nothing to compare.
                    if not truncated and "numbers" in item:
                        listed = {str(number) for number in item["numbers"]}
                        files = {n: kinds for n, kinds in files.items() if n in listed}
                    # The larger count, never the sum: two syncs may see the same push.
                    push_count = max(push_count, stored.push_count or 0)
                    if truncated:
                        pr_count = max(pr_count, stored.merged_pr_count or 0)
                    last = max(filter(None, (last, stored.last_contributed_at)), default=None)
                UserRepository.objects.update_or_create(
                    user=self.user,
                    repository_id=pk,
                    relation=UserRepository.Relation.CONTRIBUTOR,
                    defaults={
                        "merged_pr_count": pr_count,
                        "push_count": push_count,
                        "last_contributed_at": last,
                        "merged_pr_files": files,
                    },
                )
        # Last, so a failure in it leaves every contribution stored.
        self._read_changed_files(client, links, by_pk)
        return Step.DONE

    def _read_changed_files(
        self,
        client: GitHubClient,
        links: QuerySet[UserRepository],
        by_pk: Mapping[int, Mapping[str, Any]],
    ) -> None:
        """Store which kinds of file each planned pull request changed: once per pull request,
        newest first within a repository, at most ``GITHUB_CONTRIB_MAX_FILE_READS`` a sync. Not
        for forks, which never count for the profile."""
        read: int = self.job.metadata.get("contrib_files_read", 0)
        planned = links.filter(repository_id__in=by_pk).select_related("repository")
        by_repository = {link.repository_id: link for link in planned}
        for pk, item in by_pk.items():
            link = by_repository[pk]
            if link.repository.is_fork:
                continue
            files: dict[str, list[str] | None] = link.merged_pr_files
            for number in item.get("numbers", ()):
                if str(number) in files:
                    continue
                if read >= settings.GITHUB_CONTRIB_MAX_FILE_READS:
                    return
                self._check_cancelled()
                try:
                    paths, incomplete = client.list_pull_request_files(
                        link.repository.full_name, number
                    )
                except SKIPPABLE as exc:
                    # Stays unread: the next sync asks again.
                    blocked = isinstance(exc, GitHubForbidden | GitHubUnavailableForLegalReasons)
                else:
                    blocked = False
                    kinds = sorted({kind for path in paths if (kind := file_kind(path))})
                    files[str(number)] = None if incomplete else kinds
                    with job_write(self.job):
                        UserRepository.objects.filter(pk=link.pk).update(merged_pr_files=files)
                read += 1
                merge_metadata(self.job, {"contrib_files_read": read})
                if blocked:
                    break  # the project's others would be refused too

    def _check_kept(
        self, client: GitHubClient, kept: list[UserRepository], login: str
    ) -> list[int]:
        """Look up the kept repositories whose metadata is stale, those not read for longest
        first, and store what GitHub answers. Returns those that are gone, private or now the
        user's own."""
        checked: list[int] = list(self.job.metadata.get("contrib_checked", []))
        gone: list[int] = list(self.job.metadata.get("contrib_gone", []))
        fresh = _stale_before("metadata", timezone.now())
        waiting = sorted(
            (
                link.repository
                for link in kept
                if link.repository_id not in checked and link.repository.synced_at < fresh
            ),
            key=lambda repo: (repo.synced_at, repo.pk),
        )
        for repo in waiting[: max(0, settings.GITHUB_CONTRIB_MAX_REPOS - len(checked))]:
            self._check_cancelled()
            try:
                # By ID: a renamed repository is found, a new one under the old name is not.
                found = self._store_contributed_repository(
                    client, partial(client.get_repository_by_id, repo.github_id), login
                )
            except SKIPPABLE:
                found = repo.pk  # blocked right now, not gone
            if found is None:
                gone.append(repo.pk)
            checked.append(repo.pk)
            merge_metadata(self.job, {"contrib_checked": checked, "contrib_gone": gone})
        return gone

    def _step_analysis(self, client: GitHubClient) -> str:
        # Raises ProfileAnalysisError (not retried), or JobCancelled after a deletion.
        ProfileAnalysisService(self.user, job=self.job).run()
        return Step.DONE

    def _store_contributed_repository(
        self, client: GitHubClient, fetch: Callable[[], GitHubRepo], login: str
    ) -> int | None:
        """The stored repository's pk, or None when it is gone (404) or now the user's own.
        Other ``SKIPPABLE`` errors propagate: the repository is observed but unreadable."""
        try:
            gh = fetch()
            if gh.owner_login.lower() == login.lower():
                return None  # transferred to the user since: it is their own repository now
            languages = client.get_languages(gh.full_name)
        except GitHubNotFound:
            return None
        with job_write(self.job):
            repo = upsert_repository(gh, timezone.now())
            replace_languages(repo, languages)
            replace_topics(repo.pk, gh.topics)
        return repo.pk

    def _plan_contributions(
        self, login: str, prs: list[PullRequestRef], pushes: list[PushRef]
    ) -> tuple[list[dict[str, Any]], int]:
        """Group contributions by repository, drop the user's own repositories, and keep the
        top ``GITHUB_CONTRIB_MAX_REPOS`` by merged PRs, then pushes. JSON-serializable."""
        owned = {name.lower() for name in owned_by(self.user).values_list("full_name", flat=True)}
        events = [(pr.repo_full_name, "prs", pr.merged_at, pr.number) for pr in prs]
        events += [(push.repo_full_name, "pushes", push.created_at, 0) for push in pushes]
        grouped: dict[str, dict[str, Any]] = {}
        for full_name, kind, when, number in events:
            key = full_name.lower()
            if key in owned or key.split("/", 1)[0] == login.lower():
                continue
            entry = grouped.setdefault(
                key,
                {"full_name": full_name, "prs": 0, "pushes": 0, "last": None, "numbers": []},
            )
            entry[kind] += 1
            if number:  # in the search's order, most recently updated first
                entry["numbers"].append(number)
            last = parse_dt(entry["last"])
            if when and (last is None or when > last):
                entry["last"] = when.isoformat()
        ranked = sorted(grouped.values(), key=lambda e: (-e["prs"], -e["pushes"], e["full_name"]))
        return ranked[: settings.GITHUB_CONTRIB_MAX_REPOS], len(ranked)

    # --- helpers ----------------------------------------------------------------------

    def _profile(self) -> GitHubProfile:
        return GitHubProfile.objects.get(user=self.user)

    def _gives_up(self, exc: Exception) -> str | None:
        """The error code when ``exc`` is a GitHub failure that would end the job. A rejected
        token is not one: only signing in again helps, so the job has to fail."""
        if not isinstance(exc, GitHubError) or isinstance(exc, GitHubAuthError):
            return None
        decision = decide_for_job(exc, self.job.attempts)
        return decision.code if isinstance(decision, Fail) else None

    def _leave_unfinished(self, step: str, code: str) -> None:
        logger.warning("Job %s: %s not finished (%s)", self.job.pk, step, code)
        self.job.steps = {**self.job.steps, step: str(Step.SKIPPED)}
        unfinished = {**self.job.metadata.get("unfinished", {}), step: code}
        merge_metadata(self.job, {"unfinished": unfinished}, steps=self.job.steps)

    def _check_cancelled(self) -> None:
        """Cancellation check and heartbeat: called between units of work."""
        heartbeat(self.job)  # raises JobCancelled when cancelled, deleted or reclaimed

    def _set_step(self, step: str, state: str) -> None:
        self.job.steps = {**self.job.steps, step: str(state)}
        save_progress(self.job, steps=self.job.steps)


def cut_short(job: SyncJob) -> bool:
    """GitHub ended an optional step of this sync early, or its contribution search timed out, so
    another sync can add data."""
    return bool(job.metadata.get("unfinished") or job.metadata.get("contrib_prs_incomplete"))


def coverage(job: SyncJob) -> dict[str, Any] | None:
    """What a completed sync read, from the metadata written above. None for a sync from before
    ``unfinished`` was recorded. The manifest and contribution counts are None when their step
    ended before it knew them."""
    data = job.metadata
    if "unfinished" not in data:
        return None
    manifests_skipped = data.get("dependencies_skipped", [])
    manifests_read = contributed_read = None
    if "dependencies_total" in data:
        manifests_read = len(data.get("dependencies_done", [])) - len(manifests_skipped)
    if "contrib_repos_total" in data:
        contributed_read = len(data["contrib_done"]) - len(data.get("contrib_skipped", []))
    return {
        "repositories_total": data["repos_total"],
        "repositories_read": len(data["repo_ids"]),
        "repositories_unreadable": len({*data["languages_skipped"], *manifests_skipped}),
        "repositories_truncated": data["repos_truncated"],
        "manifests_total": data.get("dependencies_total"),
        "manifests_read": manifests_read,
        "contributed_total": data.get("contrib_repos_total"),
        "contributed_read": contributed_read,
        "contributions_incomplete": bool(data.get("contrib_prs_incomplete")),
        "unfinished_steps": [step for step in OPTIONAL_STEPS if step in data["unfinished"]],
    }


def _stale_before(part: str, now: datetime) -> datetime:
    return now - timedelta(hours=settings.REPO_STALE_AFTER[part])


def _manifests_unchanged(repo: Repository, now: datetime) -> bool:
    """No push since a sync read the whole repository. Read again after the usual age anyway:
    the parser, the settings or the default branch may have changed."""
    read = repo.manifests_read_at
    return (
        read is not None
        and repo.pushed_at is not None
        and repo.pushed_at < read
        and read >= _stale_before("dependencies", now)
    )


def _keep_or_remove(
    links: Iterable[UserRepository],
    done: Mapping[str, int | None],
    skipped: Iterable[str],
    *,
    cut_off: bool,
) -> tuple[list[UserRepository], list[int]]:
    """Stored links outside the plan: those to keep, and the repository ids to remove. A link
    whose repository could not be read this time is in neither."""
    unread = {name.lower() for name in skipped}
    gone = {name.lower() for name, pk in done.items() if pk is None} - unread
    kept, removed = [], []
    for link in links:
        name = link.repository.full_name.lower()
        if name in unread:
            continue
        # GitHub lists pushes for 30 days only: a stored one stays.
        if name not in gone and (link.push_count or cut_off):
            kept.append(link)
        else:
            removed.append(link.repository_id)
    return kept, removed


def _merge_by_repository(
    plan: list[dict[str, Any]], done: dict[str, int | None]
) -> dict[int, dict[str, Any]]:
    """Plan items by stored pk. Two names of one repository (renamed or transferred) add up:
    PRs and pushes summed, the latest time kept (GHS-5)."""
    by_pk: dict[int, dict[str, Any]] = {}
    for item in plan:
        pk = done.get(item["full_name"])
        if pk is None:
            continue
        merged = by_pk.get(pk)
        if merged is None:
            by_pk[pk] = dict(item)
            continue
        merged["prs"] += item["prs"]
        merged["pushes"] += item["pushes"]
        if "numbers" in item:  # a new list: the plan itself stays as stored
            merged["numbers"] = [*merged.get("numbers", ()), *item["numbers"]]
        last, other = parse_dt(merged["last"]), parse_dt(item["last"])
        if other is not None and (last is None or other > last):
            merged["last"] = item["last"]
    return by_pk
