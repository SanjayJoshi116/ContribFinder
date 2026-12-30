"""Issues a pull request says it closes (spec: issue-ingestion). Pure: no database."""

import pytest

from services.issues.mentions import MAX_ISSUES, closed_issues


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("Fixes #123", {123}),
        ("CLOSES: #1, resolved #2 and fix #3", {1, 2, 3}),
        ("closes O/R#5", {5}),
        ("closes org/other#5", set()),
        ("Resolves https://github.com/o/r/issues/7.", {7}),
        ("Resolves https://github.com/org/other/issues/7", set()),
        ("see #123", set()),
        ("prefixes #4", set()),
        ("<!-- Fixes #123 -->", set()),
        ("```\nfixes #123\n```", set()),
        ("", set()),
    ],
)
def test_closed_issues(body: str, expected: set[int]) -> None:
    assert closed_issues("Change", body, "o/r") == expected


def test_title_counts() -> None:
    assert closed_issues("Fix #9: crash", "", "o/r") == {9}


def test_number_of_issues_is_limited() -> None:
    body = " ".join(f"fixes #{n}" for n in range(1, 100))
    assert len(closed_issues("", body, "o/r")) == MAX_ISSUES
