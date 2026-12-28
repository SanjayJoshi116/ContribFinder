"""Recommendation freshness (spec: recommendation-engine; design D8).

A developer's recommendations are stale when, since the last completed generation started,
their profile was re-analyzed, a repository in their pool got new data or changed lifecycle
(analysis, refresh, failure; not a staleness mark), or the active scoring configuration
changed (also when the last generation, run under another configuration, stored nothing),
or when they have recommendations but no candidates left. A sweep coalesces the many
repository refreshes of a backlog batch into one regeneration per developer. A developer with
an active generation is skipped, and one whose latest finished generation failed waits
``RECOMMENDATION_FAILED_RETRY_MINUTES`` before the next.
"""

from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.db.models import Exists, F, OuterRef, Q, Subquery, Value
from django.db.models.fields.json import KeyTextTransform
from django.db.models.functions import Greatest
from django.utils import timezone

from accounts.models import User
from developers.models import DeveloperProfile
from jobs.models import SyncJob
from recommendations.models import Recommendation, ScoringConfig
from repositories.models import Lifecycle, RepositoryCandidate
from services.jobs import RECOMMENDATIONS, last_completed, start_recommendations
from services.repositories.staleness import PART_FIELDS
from services.sessions import users_with_session


def newly_recommended(user: User) -> Q | Value:
    """Whether a recommendation entered the user's list since the start of their last completed
    sync, to annotate. False for all while they have only their first results."""
    sync = last_completed(user)
    if sync is None or sync.started_at is None:
        return Value(False)
    earlier_results = SyncJob.objects.filter(
        user=user,
        job_type=RECOMMENDATIONS,
        status=SyncJob.Status.COMPLETED,
        completed_at__lt=sync.started_at,
    )
    if not earlier_results.exists():
        return Value(False)
    return Q(first_recommended_at__isnull=False, first_recommended_at__gte=sync.started_at)


def due_profiles(user: User | None = None) -> list[DeveloperProfile]:
    """Profiles whose recommendations are out of date, of ``user`` or of everyone. Only users
    who can have a session (``services.sessions``): nobody else can see the result. The sign-in
    checks its user again (``services.accounts``)."""
    completed = SyncJob.objects.filter(
        user=OuterRef("user"),
        job_type=RECOMMENDATIONS,
        status=SyncJob.Status.COMPLETED,
    ).order_by("-started_at")
    last_generation = completed.values("started_at")[:1]
    # The configuration the last completed generation ran under (NULL for a job from before
    # it was recorded): a change makes the developer due even if that run stored nothing.
    last_config = completed.annotate(config=KeyTextTransform("config_version", "metadata")).values(
        "config"
    )[:1]
    # One reading of the active configuration, by version: recommendations and jobs record it.
    active_version = ScoringConfig.objects.filter(is_active=True).values("version")[:1]
    outdated_config = Recommendation.objects.filter(developer=OuterRef("pk")).exclude(
        scoring_config__version=Subquery(active_version)
    )
    candidates = RepositoryCandidate.objects.filter(developer=OuterRef("pk"))
    recommendations = Recommendation.objects.filter(developer=OuterRef("pk"))
    # A staleness mark or a refresh claim changes no stored data: a repository in one of those
    # states carries that time, so it is left out. Its completed refresh or failure counts.
    pool_changed = (
        candidates.exclude(repository__lifecycle__in=(Lifecycle.STALE, Lifecycle.REFRESHING))
        .order_by(F("repository__lifecycle_changed_at").desc(nulls_last=True))
        .values("repository__lifecycle_changed_at")[:1]
    )
    # When any pooled repository last got new data: a staleness mark hides an analysis's
    # lifecycle time, never its data times.
    data_changed = (
        candidates.annotate(
            fetched=Greatest(*(f"repository__{field}" for field in PART_FIELDS.values()))
        )
        .order_by(F("fetched").desc(nulls_last=True))
        .values("fetched")[:1]
    )
    # The latest finished generation failed recently: wait before trying again (a failing
    # setup would otherwise be retried on every sweep). A later success ends the wait.
    latest_finished = (
        SyncJob.objects.filter(
            user=OuterRef(OuterRef("user")),
            job_type=RECOMMENDATIONS,
            status__in=(SyncJob.Status.COMPLETED, SyncJob.Status.FAILED),
        )
        .order_by(F("completed_at").desc(nulls_last=True))
        .values("pk")[:1]
    )
    failed_recently = SyncJob.objects.filter(
        pk=Subquery(latest_finished),
        status=SyncJob.Status.FAILED,
        completed_at__gte=timezone.now()
        - timedelta(minutes=settings.RECOMMENDATION_FAILED_RETRY_MINUTES),
    )
    profiles = (
        DeveloperProfile.objects.filter(
            Exists(candidates) | Exists(recommendations),
            user__in=users_with_session(timezone.now()),
        )
        # Aliases, not annotations: used only here, each correlated subquery runs once per
        # profile. GREATEST ignores NULLs (no pool or data time); analyzed_at is never NULL.
        .alias(
            last_generation=Subquery(last_generation),
            last_config=Subquery(last_config),
            changed=Greatest(F("analyzed_at"), Subquery(pool_changed), Subquery(data_changed)),
        )
        .exclude(Exists(failed_recently))
        .filter(
            Q(last_generation__isnull=True)
            | Q(changed__gt=F("last_generation"))
            | Exists(outdated_config)
            | (Q(last_config__isnull=False) & ~Q(last_config=Subquery(active_version)))
            | ~Exists(candidates)  # recommendations left from a pool that is now empty
        )
        .select_related("user")
    )
    if user is not None:
        profiles = profiles.filter(user=user)
    return list(profiles)


def start_due_generations(user: User | None = None) -> int:
    """Start a generation for every due developer (or only ``user``) without an active one. A
    running one is left alone: it loads current inputs, and asking it to run again would repeat
    it. A task the broker refuses is logged by ``services.dispatch`` and the sweep goes on (job
    recovery re-sends the PENDING job); anything else (a database error) fails the beat task."""
    started = 0
    for profile in due_profiles(user):
        _, created = start_recommendations(profile.user, rerun_if_running=False)
        started += created
    return started
