"""Shared issue querysets."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from .models import Issue


def attach_open_issues(rows: Iterable[Any]) -> None:
    """Set ``open_issues`` on rows that store ``issue_ids``: in their order, without the issues
    closed since. One query, for the fields ``SearchIssueSerializer`` shows (a body is long)."""
    rows = list(rows)
    known = Issue.objects.only("number", "title", "contribution_type", "html_url").in_bulk(
        {pk for row in rows for pk in row.issue_ids}
    )
    for row in rows:
        row.open_issues = [known[pk] for pk in row.issue_ids if pk in known]
