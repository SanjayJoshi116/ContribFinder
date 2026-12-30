"""Issues a pull request says it closes (spec: issue-ingestion "Issues mentioned by open pull
requests"). Pure: takes GitHub's text, returns only issue numbers."""

from __future__ import annotations

import re

from services.profiling.text import strip_code_fences, strip_html_comments

# GitHub's closing keywords, then ``#1``, ``owner/name#1`` or the issue's address.
_CLOSES = re.compile(
    r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?):?\s+"
    r"(?:(?P<repo>[\w.-]+/[\w.-]+)?#|https://github\.com/(?P<url>[\w.-]+/[\w.-]+)/issues/)"
    r"(?P<number>\d{1,9})\b",
    re.IGNORECASE,
)
# One text cannot fill the repository's row.
MAX_ISSUES = 20


def closed_issues(title: str, body: str, full_name: str) -> set[int]:
    """Numbers of the issues of ``full_name`` that the pull request says it closes."""
    text = f"{title}\n{strip_code_fences(strip_html_comments(body))}"
    found: set[int] = set()
    for match in _CLOSES.finditer(text):
        repo = match["repo"] or match["url"]
        if repo is None or repo.lower() == full_name.lower():
            found.add(int(match["number"]))
            if len(found) == MAX_ISSUES:
                break
    return found
