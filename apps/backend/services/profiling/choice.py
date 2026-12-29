"""What the user leaves out of their profile: repositories, contributed projects, and single
skills and interests."""

from __future__ import annotations

from collections.abc import Collection

from django.db import transaction

from accounts.models import User
from developers.models import DeveloperProfile
from repositories.models import UserRepository
from repositories.queries import choosable_links
from services.jobs import active_jobs_for_update, analyze_new_choice
from services.locks import lock_developer

from .taxonomy import INTERESTS_BY_SLUG, SKILLS_BY_SLUG


class NotChoosable(Exception):
    """The set names a repository without a link of this relation, or a fork."""


def leave_out(
    user: User,
    repository_ids: Collection[int],
    relation: UserRepository.Relation = UserRepository.Relation.OWNER,
) -> list[int]:
    """Store the complete set of left-out repositories of one relation (own or contributed) and,
    when it changed, start one analysis. Locks the jobs before the links, as a sync and a data
    deletion do."""
    chosen = set(repository_ids)
    with transaction.atomic():
        active = list(active_jobs_for_update(user.pk))
        links = {
            link.repository_id: link
            for link in choosable_links(user, relation)
            .order_by("pk")
            .select_for_update(of=("self",))
        }
        if chosen - links.keys():
            raise NotChoosable
        changed = [link for pk, link in links.items() if link.counts_for_profile == (pk in chosen)]
        if changed:
            for link in changed:
                link.counts_for_profile = not link.counts_for_profile
            UserRepository.objects.bulk_update(changed, ["counts_for_profile"])
            analyze_new_choice(user, active)
    return sorted(chosen)


class UnknownEntry(Exception):
    """The set names a skill or interest that is not in the catalog, or too many."""


def hide(
    user: User, skills: Collection[str], interests: Collection[str]
) -> DeveloperProfile | None:
    """Store the complete set of hidden skills and interests (catalog slugs) and, when it
    changed, start one analysis, which leaves them out. None without an analyzed profile."""
    if set(skills) - SKILLS_BY_SLUG.keys() or set(interests) - INTERESTS_BY_SLUG.keys():
        raise UnknownEntry
    chosen = (sorted(set(skills)), sorted(set(interests)))
    with transaction.atomic():
        active = list(active_jobs_for_update(user.pk))
        profile = lock_developer(user.pk)
        if profile is not None and (profile.hidden_skills, profile.hidden_interests) != chosen:
            profile.hidden_skills, profile.hidden_interests = chosen
            profile.save(update_fields=["hidden_skills", "hidden_interests"])
            analyze_new_choice(user, active)
    return profile
