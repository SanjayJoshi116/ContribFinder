"""Offers to work on an issue (change offers-on-issues)."""

import time
from datetime import timedelta

import pytest
from django.utils import timezone

from e2e.builders import fresh_repo
from issues.models import Issue
from services.issues.offers import is_offer
from services.repositories.analysis import Outcome

from .repo_fixtures import API, analyze, comment_payload, issue_payload, same_repository
from .shared_fixtures import public_client  # noqa: F401


@pytest.mark.parametrize(
    "text",
    [
        "I'd like to pick this up if that's okay.",
        "Hi! I\u2019D LIKE TO WORK ON THIS",
        "Can I take this one?",
        "could you assign it to me?",
        "If the direction is fine, I will open a PR with unit tests.",
        "I can open a small PR with tests.",
        "/assign",
        "Could I take the migration recipe?",
        "Can I take a stab at this?",
        "Can I fix this?",
        "Let me know if I can take this.",
        "I can fix this if nobody else is on it.",
        "> Is anybody on it?\n\nI'm working on this.",
    ],
)
def test_offers(text: str) -> None:
    assert is_offer(text)


@pytest.mark.parametrize(
    "text",
    [
        "All yours if you want to pick it up.",
        "If you want to work on it, start with the parser.",
        "> I'd like to work on this\n\nAny news?",
        "```\nI'd like to work on this\n```",
        "I'll open a separate issue.",
        "I can't fix this.",
        "How can I fix this?",
        "Where can I help?",
        "what can i try next?",
        "Can I fix the port in the config?",
        "Can I take a look at your settings?",
        "I can fix this by downgrading to 1.2",
        "I'm not sure if I can fix this",
        "",
    ],
)
def test_not_offers(text: str) -> None:
    assert not is_offer(text)


def test_many_blank_lines_are_quick() -> None:
    started = time.process_time()
    assert is_offer("\n" * 60_000 + "/assign")
    assert time.process_time() - started < 1  # about 30 seconds when the pattern crosses lines


ISSUES = f"{API}/repos/encode/httpx/issues"
OFFER = "I'd like to work on this."
AT = "2026-12-16T10:00:00+00:00"


def commented(number: int, updated: str = "2026-12-20T10:00:00Z") -> dict[str, object]:
    return issue_payload(number, comments=1, updated_at=updated)


@pytest.mark.django_db
@pytest.mark.respx(assert_all_called=False)
def test_offers_are_stored_kept_and_removed(client, respx_mock) -> None:
    same_repository(respx_mock, "encode/httpx", 7)
    repo = fresh_repo(issues_synced_at=None)
    listing = respx_mock.get(ISSUES).respond(200, json=[commented(1), commented(2)])
    comments = respx_mock.get(f"{ISSUES}/comments").respond(
        200, json=[comment_payload(1, OFFER), comment_payload(99, OFFER)]
    )

    def refresh() -> dict[str, str]:
        assert analyze(client, repo, ["issues"]) == Outcome.ANALYZED
        repo.refresh_from_db()
        return dict(repo.issue_offers or {})

    assert refresh() == {"1": AT}  # 99 is not a stored issue
    assert refresh() == {"1": AT}
    assert comments.call_count == 1  # nothing changed

    # Another comment: the page no longer reaches the old offer.
    listing.respond(200, json=[commented(1), commented(2, "2026-12-21T10:00:00Z")])
    comments.respond(200, json=[comment_payload(2, OFFER)])
    assert refresh() == {"1": AT, "2": AT}
    assert comments.call_count == 2

    listing.respond(200, json=[commented(2, "2026-12-21T10:00:00Z")])
    assert refresh() == {"2": AT}
    assert comments.call_count == 2


@pytest.mark.django_db
@pytest.mark.respx(assert_all_called=False)
def test_no_request_without_comments_and_failure_keeps_issues(
    client,
    respx_mock,
) -> None:
    same_repository(respx_mock, "encode/httpx", 7)
    repo = fresh_repo(issues_synced_at=None)
    listing = respx_mock.get(ISSUES).respond(200, json=[issue_payload(1)])
    comments = respx_mock.get(f"{ISSUES}/comments").respond(403, json={"message": "no"})
    analyze(client, repo, ["issues"])
    assert not comments.called

    synced = timezone.now() - timedelta(hours=7)
    type(repo).objects.filter(pk=repo.pk).update(issues_synced_at=synced)
    listing.respond(200, json=[commented(1), commented(2)])
    assert analyze(client, repo, ["issues"]) == Outcome.FAILED
    repo.refresh_from_db()
    assert repo.issues_synced_at == synced
    assert list(Issue.objects.values_list("number", flat=True)) == [1]
