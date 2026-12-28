import os
from argparse import ArgumentParser
from typing import Any

from django.core.management.base import BaseCommand, CommandError

from core.reports import share_text, write_json
from services.github.client import GitHubClient
from services.github.errors import (
    GitHubAuthError,
    GitHubError,
    GitHubRateLimited,
    GitHubTransientError,
)
from services.profiling.pull_request_languages import measure


class Command(BaseCommand):
    help = (
        "Measure on public GitHub accounts how often merged pull requests touched the languages "
        "they are evidence for. Needs a token in GITHUB_TOKEN; uses no database. Totals only: no "
        "login, repository or file name is printed. About one request per pull request."
    )

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument(
            "--login", action="append", required=True, help="A GitHub account (repeatable)."
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=100,
            help="Pull requests read per account, the most recently updated first (100).",
        )
        parser.add_argument("--json", metavar="OUT", help="Also write the report here.")

    def handle(self, *args: Any, **options: Any) -> None:
        if options["limit"] < 1:
            raise CommandError("--limit must be at least 1.")
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise CommandError("Set GITHUB_TOKEN.")
        logins = list(dict.fromkeys(login.strip().lower() for login in options["login"]))
        try:
            with GitHubClient(token, cache_scope="pull-request-languages") as client:
                report = measure(client, logins, options["limit"])
        except GitHubError as exc:
            raise CommandError(_reason(exc)) from None
        self._print(report)
        if options["json"]:
            write_json(options["json"], report, what="Report")
            self.stdout.write(f"Report written to {options['json']}")

    def _print(self, report: dict[str, Any]) -> None:
        pairs, unclear = report["pairs"], report["pairs_unclear"]
        missed, read = report["pairs_not_touched"], report["pull_requests_read"]
        clear = pairs - unclear
        extensions = ", ".join(f"{e} {n}" for e, n in report["unknown_extensions"].items())
        for line in (
            f"accounts: {report['accounts']}, "
            f"{report['accounts_without_pull_requests']} without merged pull requests, "
            f"{report['accounts_cut_off']} cut off by --limit",
            f"pull requests: {read} read, {report['pull_requests_left_out']} left out "
            "(not completely readable)",
            f"  touched none of their languages: {report['pull_requests_not_touching']}",
            f"pairs of project and language: {pairs}, {unclear} unclear",
            f"  not touched by any pull request: {missed} of {clear}, "
            f"share {share_text(missed / clear if clear else None)}",
            f"files of no known language: {extensions or 'none'}",
        ):
            self.stdout.write(line)


def _reason(exc: GitHubError) -> str:
    """Without the error's own text: it can name a repository."""
    if isinstance(exc, GitHubRateLimited):
        return f"GitHub limits the requests. Try again in {exc.retry_after} seconds."
    if isinstance(exc, GitHubAuthError):
        return "GitHub refused the token."
    if isinstance(exc, GitHubTransientError):
        return "GitHub could not be reached."
    return "GitHub cannot search one of the accounts. Check the logins."
