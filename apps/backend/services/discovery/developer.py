"""What a GitHub search needs to know about the developer (discovery, keyword search)."""

from __future__ import annotations

from accounts.models import User
from developers.models import DeveloperProfile, DeveloperSkill
from github.models import GitHubProfile
from repositories.models import Repository, UserRepository

from .queries import SkillSignal


def github_login(user: User) -> str:
    profile = GitHubProfile.objects.filter(user=user).first()
    if profile is not None:
        return profile.login
    account = getattr(user, "github_account", None)
    return account.username if account is not None else ""


def owned_names(user: User) -> set[str]:
    """Lowercased full names of the user's own repositories."""
    return {
        name.lower()
        for name in Repository.objects.filter(
            user_links__user=user, user_links__relation=UserRepository.Relation.OWNER
        ).values_list("full_name", flat=True)
    }


def skill_signals(profile: DeveloperProfile) -> tuple[SkillSignal, ...]:
    developer_skills = (
        DeveloperSkill.objects.filter(profile=profile)
        .select_related("skill")
        .prefetch_related("evidence")
    )
    return tuple(
        SkillSignal(ds.skill.slug, ds.confidence, frozenset(e.source for e in ds.evidence.all()))
        for ds in developer_skills
    )
