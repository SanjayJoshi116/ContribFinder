from rest_framework import serializers

from repositories.models import (
    Repository,
    RepositoryLanguage,
    RepositoryTopic,
    UserRepository,
)

from .models import GitHubProfile


class GitHubProfileSerializer(serializers.ModelSerializer[GitHubProfile]):
    """Synced GitHub profile. The README body is not included here (Phase 3 analyses it)."""

    class Meta:
        model = GitHubProfile
        fields = [
            "login",
            "name",
            "bio",
            "avatar_url",
            "public_repos",
            "github_created_at",
            "has_profile_readme",
            "synced_at",
        ]
        read_only_fields = fields


class RepositoryLanguageSerializer(serializers.ModelSerializer[RepositoryLanguage]):
    class Meta:
        model = RepositoryLanguage
        fields = ["language", "bytes"]
        read_only_fields = fields


class RepositorySerializer(serializers.ModelSerializer[Repository]):
    languages = RepositoryLanguageSerializer(many=True, read_only=True)
    topics: serializers.SlugRelatedField[RepositoryTopic] = serializers.SlugRelatedField(
        many=True, read_only=True, slug_field="topic"
    )

    counts_for_profile = serializers.BooleanField(
        read_only=True, help_text="False when the user left it out. Forks never count."
    )

    class Meta:
        model = Repository
        fields = [
            "id",
            "full_name",
            "name",
            "owner_login",
            "description",
            "html_url",
            "default_branch",
            "stars",
            "forks",
            "open_issues",
            "primary_language",
            "license_spdx",
            "is_fork",
            "is_archived",
            "github_created_at",
            "github_updated_at",
            "pushed_at",
            "languages",
            "topics",
            "counts_for_profile",
        ]
        read_only_fields = fields


class ContributionSerializer(serializers.ModelSerializer[UserRepository]):
    """A project the user contributed to. ``id`` is the repository's."""

    id = serializers.IntegerField(source="repository_id", read_only=True)
    full_name = serializers.CharField(source="repository.full_name", read_only=True)
    html_url = serializers.CharField(source="repository.html_url", read_only=True)
    description = serializers.CharField(source="repository.description", read_only=True)

    class Meta:
        model = UserRepository
        fields = [
            "id",
            "full_name",
            "html_url",
            "description",
            "merged_pr_count",
            "push_count",
            "last_contributed_at",
            "counts_for_profile",
        ]
        read_only_fields = fields


class ExcludedRepositoriesSerializer(serializers.Serializer[dict[str, list[int]]]):
    """The complete set of own repositories, or of contributed projects, left out of the profile."""

    repository_ids = serializers.ListField(child=serializers.IntegerField())
