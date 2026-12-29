"""The skills a user wants to learn (spec: learning-goals). A wish, never part of the profile's
evidence: searches and ranking read it next to the shown skills."""

from __future__ import annotations

from collections.abc import Sequence

from django.db import transaction

from accounts.models import User
from developers.models import DeveloperProfile
from services.jobs import active_jobs_for_update, start_discovery, start_recommendations
from services.locks import lock_developer

from .choice import UnknownEntry
from .taxonomy import SKILLS_BY_SLUG

MAX_GOALS = 3


def set_goals(user: User, slugs: Sequence[str]) -> DeveloperProfile | None:
    """Store the complete list of goals (catalog slugs, at most ``MAX_GOALS``) and, when it
    changed, look for projects again. None without an analyzed profile."""
    goals = list(dict.fromkeys(slugs))
    if len(goals) > MAX_GOALS or set(goals) - SKILLS_BY_SLUG.keys():
        raise UnknownEntry
    with transaction.atomic():
        list(active_jobs_for_update(user.pk))  # jobs before the profile (services/locks.py)
        profile = lock_developer(user.pk)
        if profile is not None and profile.learning_goals != goals:
            profile.learning_goals = goals
            profile.save(update_fields=["learning_goals"])
            job, _ = start_discovery(user, rerun_if_running=True)
            if job is None:  # no GitHub account to search with
                start_recommendations(user)
    return profile
