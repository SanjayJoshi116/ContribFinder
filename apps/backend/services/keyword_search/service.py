"""Keyword search run (spec: keyword-search).

Steps, persisted on the SyncJob and resumable: ``search`` (GitHub queries, discovery filters,
the choice of repositories) → ``analysis`` (shared repository analysis) → ``ranking`` (the
recommendation pipeline on those repositories only). Writes shared repository data and the
search's own results, never the candidate pool or recommendations. A search for one project looks
it up instead of searching, and records why when it is no match. The keyword is user data, also
when it names a project: never log it.
"""

from __future__ import annotations

from collections.abc import Iterator
from functools import partial
from itertools import zip_longest

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from accounts.models import User
from feedback.models import DismissedRepository
from jobs.models import SyncJob
from recommendations.models import RESTORED, KeywordSearch, KeywordSearchResult, SearchOutcome
from repositories.models import Repository
from services.discovery.developer import github_login, owned_names, skill_signals
from services.discovery.filters import (
    REPOSITORY_UNAVAILABLE,
    FilterConfig,
    has_dependencies_annotation,
    prefilter,
    stored_result_not_code,
    suspected_list,
)
from services.discovery.queries import QueryConfig
from services.errors import JobCancelled, PermanentJobError
from services.github.client import GitHubClient, GitHubRepo
from services.github.errors import (
    GitHubClientError,
    GitHubForbidden,
    GitHubNotFound,
    GitHubValidationError,
)
from services.github.storage import store_search_results
from services.github.usage import recorded_usage
from services.job_guard import heartbeat, job_write, merge_metadata, save_progress
from services.jobs import KEYWORD_SEARCH_STEPS
from services.locks import lock_developer
from services.matching.features import load_developer, load_repositories
from services.ranking.explain import as_json, reasons
from services.ranking.service import active_config, rank_stored, technologies_json
from services.repositories.batch import analyze_batch, needs_analysis
from services.repositories.lifecycle import recheck_eligibility

from .query import plan, project

Step = SyncJob.StepState


class SearchRefused(PermanentJobError):
    code = "search_refused"


def current_outcome(search: KeywordSearch) -> str:
    """The stored outcome, unless the project was hidden then and is not any more."""
    github_id = search.job.metadata.get("project_github_id")
    if search.outcome != SearchOutcome.DISMISSED or github_id is None:
        return search.outcome
    hidden = DismissedRepository.objects.filter(
        user_id=search.job.user_id, repository__github_id=github_id
    )
    return search.outcome if hidden.exists() else RESTORED


class KeywordSearchService:
    def __init__(self, job: SyncJob) -> None:
        self.job = job
        self.user: User = job.user

    def run(self) -> None:
        search = (
            KeywordSearch.objects.select_related("developer").filter(job_id=self.job.pk).first()
        )
        if search is None:  # deleted, or replaced after this job was given up
            raise JobCancelled()
        self.search = search
        self.now = timezone.now()
        with recorded_usage(self.job) as self.usage:
            for step in KEYWORD_SEARCH_STEPS:
                if self.job.steps.get(step) == Step.DONE:
                    continue
                self._set_step(step, Step.RUNNING)
                try:
                    getattr(self, f"_step_{step}")()
                except Exception:
                    self._set_step(step, Step.FAILED)
                    raise
                self._set_step(step, Step.DONE)

    # --- steps ------------------------------------------------------------------------

    def _step_search(self) -> None:
        login = github_login(self.user)
        if project(self.search.keyword):
            self._look_up(login)
            return
        queries = plan(
            self.search.keyword,
            skill_signals(self.search.developer),
            login=login,
            now=self.now,
            cfg=QueryConfig.from_settings(),
        )
        pages: list[list[GitHubRepo]] = []
        incomplete = False
        with GitHubClient.for_user(self.user, usage=self.usage) as client:
            for query in queries:
                heartbeat(self.job)
                try:
                    page, partly = client.search_repositories(
                        query, settings.DISCOVERY_RESULTS_PER_QUERY
                    )
                except GitHubValidationError:
                    continue
                pages.append(page)
                incomplete |= partly
        if not pages:
            raise SearchRefused("GitHub refused every search")
        chosen = self._choose(pages, login)
        with job_write(self.job):
            stored = self._store([gh for gh, _ in chosen])
            ranks = {stored[gh.github_id].pk: rank for gh, rank in chosen}
            KeywordSearch.objects.filter(pk=self.search.pk).update(incomplete=incomplete)
            merge_metadata(
                self.job,
                {
                    "queries": len(queries),
                    "queries_refused": len(queries) - len(pages),
                    "results_found": sum(len(page) for page in pages),
                    "chosen": list(ranks.items()),  # pairs: JSON object keys would be text
                },
            )

    def _step_analysis(self) -> None:
        # Resumable without a record: a repository already analyzed is fresh, and one that
        # failed waits its retry delay.
        todo = [
            repo.pk
            for repo in Repository.objects.filter(pk__in=self._ranks()).order_by("pk")
            if needs_analysis(repo, self.now)
        ]
        for _ in analyze_batch(
            todo,
            user=self.user,
            client_factory=partial(GitHubClient.for_user, usage=self.usage),
            check_cancelled=lambda: heartbeat(self.job),
            now=self.now,
        ):
            pass

    def _step_ranking(self) -> None:
        ranks, config = self._ranks(), active_config()
        dev = load_developer(self.search.developer)
        repositories = load_repositories(self.user.pk, ranks, now=self.now)
        ranked = rank_stored(dev, repositories, config, self.now)
        # Never analyzed (another job holds it) or unavailable on GitHub: nothing is known about
        # its fit. The rest that was not loaded is ineligible or was dismissed meanwhile.
        unchecked = (
            Repository.objects.filter(pk__in=ranks.keys() - {repo.id for repo in repositories})
            .filter(Q(is_eligible=None) | Q(ineligible_reason=REPOSITORY_UNAVAILABLE))
            .count()
        )
        with job_write(self.job):
            lock_developer(self.user.pk)
            self.search.results.all().delete()
            KeywordSearchResult.objects.bulk_create(
                KeywordSearchResult(
                    search=self.search,
                    repository_id=s.repo.id,
                    position=position,
                    match_label=s.label,
                    technologies=technologies_json(dict(s.techs), dev),
                    activity_label=s.repo.snapshot.activity_label if s.repo.snapshot else "",
                    relevant_issue_count=len(s.issues.issues),
                    issue_ids=[m.issue.id for m in s.issues.issues],
                    reasons=as_json(reasons(s.signals, s.parts)),
                )
                for position, s in enumerate(ranked, start=1)
            )
            KeywordSearch.objects.filter(pk=self.search.pk).update(
                analyzed_count=len(ranks) - unchecked,
                left_out_count=len(repositories) - len(ranked),
                unchecked_count=unchecked,
                outcome=self._outcome(bool(repositories), bool(ranked)),
            )

    # --- helpers ------------------------------------------------------------------------

    def _look_up(self, login: str) -> None:
        """The one project the search names, chosen unless a rule already leaves it out. Its stars
        do not matter: the limits exist because a search needs a cut."""
        gh: GitHubRepo | None = None
        heartbeat(self.job)
        with GitHubClient.for_user(self.user, usage=self.usage) as client:
            try:
                gh = client.get_repository(self.search.keyword)
            except GitHubNotFound:
                outcome = SearchOutcome.NOT_FOUND.value
            except (GitHubForbidden, GitHubClientError):  # blocked, for example
                outcome = SearchOutcome.UNCHECKED.value
            else:
                outcome = self._left_out(gh, login)
        with job_write(self.job):
            chosen = []
            if gh is not None and not outcome:
                chosen = [(self._store([gh])[gh.github_id].pk, 1)]
            KeywordSearch.objects.filter(pk=self.search.pk).update(outcome=outcome)
            # The project itself: its name may change before `current_outcome` asks for it.
            project_id = gh.github_id if gh is not None else None
            merge_metadata(self.job, {"chosen": chosen, "project_github_id": project_id})
        self.search.outcome = outcome

    def _store(self, repos: list[GitHubRepo]) -> dict[int, Repository]:
        """Store what GitHub just answered and judge it again: a repository whose parts are all
        fresh is not analyzed, and would keep a reason that is no longer true."""
        stored = store_search_results(repos, self.now)
        recheck_eligibility([repo.pk for repo in stored.values()], now=self.now)
        return stored

    def _left_out(self, gh: GitHubRepo, login: str) -> str:
        """Why the project's GitHub data already rules it out, or empty."""
        dismissed = DismissedRepository.objects.filter(
            user=self.user, repository__github_id=gh.github_id
        )
        if dismissed.exists():
            return SearchOutcome.DISMISSED
        cfg, owned = FilterConfig.from_settings(), owned_names(self.user)
        return (
            prefilter(gh, login=login, owned=owned, now=self.now, cfg=cfg, check_stars=False) or ""
        )

    def _outcome(self, loaded: bool, matched: bool) -> str:
        """The outcome of a search for one project; empty for a keyword."""
        if self.search.outcome or not project(self.search.keyword):
            return self.search.outcome
        if loaded:
            return SearchOutcome.MATCH if matched else SearchOutcome.NO_MATCH
        repo = Repository.objects.filter(pk__in=self._ranks()).first()
        if repo is not None and repo.is_eligible:  # not loaded all the same: dismissed meanwhile
            return SearchOutcome.DISMISSED
        reason = repo.ineligible_reason if repo is not None else ""
        return reason if reason in SearchOutcome.values else SearchOutcome.UNCHECKED

    def _choose(self, pages: list[list[GitHubRepo]], login: str) -> list[tuple[GitHubRepo, int]]:
        """The first repositories that pass the discovery filters, with their search rank."""
        owned, cfg = owned_names(self.user), FilterConfig.from_settings()
        dismissed = set(
            DismissedRepository.objects.filter(user=self.user).values_list(
                "repository__github_id", flat=True
            )
        )
        # Only a suspected list needs its stored row (`stored_result_not_code`).
        suspected = {
            gh.github_id
            for page in pages
            for gh in page
            if suspected_list(gh.full_name, gh.topics, cfg)
        }
        stored = {
            repo.github_id: repo
            for repo in Repository.objects.filter(github_id__in=suspected).annotate(
                has_dependencies=has_dependencies_annotation()
            )
        }
        chosen: dict[int, tuple[GitHubRepo, int]] = {}
        for rank, gh in _in_turn(pages):
            if len(chosen) == settings.KEYWORD_SEARCH_MAX_REPOSITORIES:
                break
            if gh.github_id in chosen or gh.github_id in dismissed:
                continue
            if prefilter(gh, login=login, owned=owned, now=self.now, cfg=cfg):
                continue
            known = stored.get(gh.github_id)
            if known is not None and stored_result_not_code(gh, known, cfg):
                continue
            chosen[gh.github_id] = (gh, rank)
        return list(chosen.values())

    def _ranks(self) -> dict[int, int]:
        return dict(self.job.metadata["chosen"])

    def _set_step(self, step: str, state: str) -> None:
        self.job.steps = {**self.job.steps, step: str(state)}
        save_progress(self.job, steps=self.job.steps)


def _in_turn(pages: list[list[GitHubRepo]]) -> Iterator[tuple[int, GitHubRepo]]:
    """The first result of every page, then the second of every page, and so on."""
    for rank, row in enumerate(zip_longest(*pages), start=1):
        for gh in row:
            if gh is not None:
                yield rank, gh
