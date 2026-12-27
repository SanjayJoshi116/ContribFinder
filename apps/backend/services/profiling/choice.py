"""Which of the user's own repositories count for their profile."""

from __future__ import annotations

from collections.abc import Collection

from django.db import transaction

from accounts.models import User
from repositories.models import UserRepository
from services.jobs import active_jobs_for_update, analyze_new_choice


class NotOwnRepositories(Exception):
    """The set names a repository the user does not own, or a fork."""


def leave_out(user: User, repository_ids: Collection[int]) -> list[int]:
    """Store the complete set of left-out repositories and, when it changed, start one analysis.
    Locks the jobs before the links, as a sync and a data deletion do."""
    chosen = set(repository_ids)
    with transaction.atomic():
        active = list(active_jobs_for_update(user.pk))
        links = {
            link.repository_id: link
            for link in UserRepository.objects.filter(
                user=user, relation=UserRepository.Relation.OWNER, repository__is_fork=False
            )
            .order_by("pk")
            .select_for_update(of=("self",))
        }
        if chosen - links.keys():
            raise NotOwnRepositories
        changed = [link for pk, link in links.items() if link.counts_for_profile == (pk in chosen)]
        if changed:
            for link in changed:
                link.counts_for_profile = not link.counts_for_profile
            UserRepository.objects.bulk_update(changed, ["counts_for_profile"])
            analyze_new_choice(user, active)
    return sorted(chosen)
