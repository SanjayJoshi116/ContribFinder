import os
from typing import Any

from django.core.management.base import BaseCommand, CommandError

from services.github.api_check import COULD_NOT_CHECK, differences
from services.github.client import GitHubClient

DIFFERENCE, NOT_CHECKED = 1, 2


class Command(BaseCommand):
    help = (
        "Check against the real GitHub API that public answers still hold every value the app "
        "relies on. Needs a token in GITHUB_TOKEN; uses no database. Exit code 0: fine, "
        "1: something changed, 2: could not check."
    )
    requires_system_checks: list[str] = []

    def handle(self, *args: Any, **options: Any) -> None:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise CommandError("Set GITHUB_TOKEN.", returncode=NOT_CHECKED)
        try:
            with GitHubClient(token, cache_scope="api-check") as client:
                problems, notices = differences(client)
        except COULD_NOT_CHECK as exc:
            raise CommandError(f"Could not check: {exc}", returncode=NOT_CHECKED) from None
        for notice in notices:
            self.stdout.write(notice)
        if problems:
            raise CommandError("\n".join(problems), returncode=DIFFERENCE)
        self.stdout.write("GitHub's answers hold every checked value.")
