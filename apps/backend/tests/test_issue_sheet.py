"""Blind issue sheet (change match-issues-by-content)."""

import json
from datetime import timedelta

import pytest
from django.core.management import CommandError, call_command
from django.utils import timezone

from e2e.builders import make_issue
from issues.models import Issue, RecommendedIssue
from recommendations.models import Recommendation
from services.evaluation.blind import read_grades
from services.evaluation.issue_sheet import BEFORE, NOW, write_issue_sheet
from services.evaluation.sheet import SheetError

from .test_recommendation_generation import (  # noqa: F401 - pytest fixtures
    developer,
    generate,
    pool,
)

pytestmark = [pytest.mark.django_db, pytest.mark.respx(assert_all_called=False)]


@pytest.fixture
def generated(user, developer, pool):
    """Issue 1 fits in both, issue 2 only by its stored (old) analysis, issue 3 only now."""
    repo = pool["django"]
    django = [{"slug": "django", "source": "body"}]
    make_issue(repo, 1, title="Django admin is slow", technologies=django)
    make_issue(repo, 2, title="Button broken", body="- Django version: 5.2", technologies=django)
    make_issue(repo, 3, title="=Django form", raw_labels=[], technologies=[])
    generate(user)
    assert set(RecommendedIssue.objects.values_list("issue__number", flat=True)) == {1, 2}
    return user


def test_sheet_is_blind_and_the_key_names_the_sides(generated) -> None:
    before = list(Issue.objects.values()), list(RecommendedIssue.objects.values())
    sheet = write_issue_sheet(generated.pk, timezone.now())
    assert sheet.key == {
        "encode/django-tool#2": BEFORE,
        "encode/django-tool#3": NOW,
    }
    assert not any(side in sheet.text for side in (BEFORE, NOW))
    assert "'=Django form" in sheet.text  # never a formula
    assert "technologies in the profile: Django, Python" in sheet.text
    assert (list(Issue.objects.values()), list(RecommendedIssue.objects.values())) == before


def test_same_seed_gives_the_same_sheet(generated) -> None:
    now = timezone.now()
    assert write_issue_sheet(generated.pk, now, 1) == write_issue_sheet(generated.pk, now, 1)


def test_nothing_to_compare(generated, tmp_path, capsys) -> None:
    Issue.objects.exclude(number=1).delete()
    sheet = tmp_path / "s.csv"
    call_command("issue_sheet", sheet=str(sheet), key=str(tmp_path / "k"), user_id=generated.pk)
    assert "no sheet written" in capsys.readouterr().out
    assert not sheet.exists()


@pytest.mark.parametrize(
    "change",
    [
        {"state": "closed"},
        {"has_assignee": True},
        {"is_locked": True},
        {"github_updated_at": timezone.now() - timedelta(days=4000)},
    ],
    ids=["closed", "assigned", "locked", "old"],
)
def test_project_with_a_changed_issue_is_left_out(generated, tmp_path, capsys, change) -> None:
    Issue.objects.filter(number=1).update(**change)
    sheet = tmp_path / "s.csv"
    call_command("issue_sheet", sheet=str(sheet), key=str(tmp_path / "k"), user_id=generated.pk)
    output = capsys.readouterr().out
    assert "since the list was made: 1." in output and "no sheet written" in output
    assert not sheet.exists()


def test_project_analyzed_after_the_list_is_left_out(generated) -> None:
    Issue.objects.filter(number=3).update(analyzed_at=timezone.now())
    found = write_issue_sheet(generated.pk, timezone.now())
    assert (found.key, found.left_out) == ({}, 1)


def test_an_issue_a_rule_leaves_out_stays(generated) -> None:
    Issue.objects.filter(number=1).update(raw_labels=["blocked"])
    found = write_issue_sheet(generated.pk, timezone.now())
    assert found.key["encode/django-tool#1"] == BEFORE
    assert found.left_out == 0


def test_user_without_a_profile(user) -> None:
    Recommendation.objects.all().delete()
    with pytest.raises(SheetError, match="no analyzed developer profile"):
        write_issue_sheet(user.pk, timezone.now())


KEY = {"a/b#1": BEFORE, "a/b#2": NOW, "a/b#3": NOW, "a/b#4": BEFORE}


def graded(*rows: str) -> str:
    return "# guide\nissue,title,url,grade,note\n" + "\n".join(rows)


def test_grades_per_side() -> None:
    text = graded("a/b#1,t,u,0,", "a/b#2,t,u,2,", 'a/b#3,"two\nlines",u,1,', "a/b#4,t,u,,")
    assert read_grades(text, "issue", KEY) == {BEFORE: [0], NOW: [2, 1]}


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        (["a/b#1,t,u,3,"], "Row 3: grade '3' is not 0, 1 or 2"),
        (["a/b#9,t,u,1,"], "a/b#9 is not in the key"),
        (["a/b#1,t,u,1,", "a/b#1,t,u,1,"], "more than once"),
    ],
)
def test_invalid_sheets(rows: list[str], message: str) -> None:
    with pytest.raises(SheetError, match=message):
        read_grades(graded(*rows), "issue", KEY)


def test_command_round_trip(generated, tmp_path, capsys) -> None:
    sheet, key = tmp_path / "sheet.csv", tmp_path / "key.json"
    call_command("issue_sheet", sheet=str(sheet), key=str(key), user_id=generated.pk)
    assert len(json.loads(key.read_text(encoding="utf-8"))) == 2
    with pytest.raises(CommandError, match="may hold grades"):
        call_command("issue_sheet", sheet=str(sheet), key=str(key), user_id=generated.pk)
    written, other = key.read_bytes(), tmp_path / "other.csv"
    with pytest.raises(CommandError, match="another sheet may need it"):
        call_command("issue_sheet", sheet=str(other), key=str(key), user_id=generated.pk)
    assert key.read_bytes() == written
    assert not other.exists()
    capsys.readouterr()
    call_command("issue_sheet", sheet=str(sheet), key=str(key), grades=True)
    output = capsys.readouterr().out
    assert "only now: no grades (0 graded)" in output
    assert "cannot be told" in output
