"""Blind project sheet (change project-sheet)."""

import csv
import io
import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from django.core.management import CommandError, call_command
from django.utils import timezone

from e2e.builders import add_candidate
from jobs.models import SyncJob
from repositories.models import CandidateDiscovery, Repository, RepositoryCandidate
from services.evaluation.project_sheet import COMPARISONS, write_project_sheet

from .repo_fixtures import repo_payload
from .shared_fixtures import developer, single_band  # noqa: F401
from .test_github_client import API
from .test_recommendation_generation import ready_repo

pytestmark = [pytest.mark.django_db, pytest.mark.respx(assert_all_called=False)]

FULL, LOWERED = COMPARISONS["ceilings"].old, COMPARISONS["ceilings"].new
SEARCHED, STORED = COMPARISONS["stored"].old, COMPARISONS["stored"].new


def rows(text: str) -> list[dict[str, str]]:
    body = "".join(line for line in text.splitlines(keepends=True) if not line.startswith("#"))
    return list(csv.DictReader(io.StringIO(body)))


def state() -> list[Any]:
    models = (Repository, RepositoryCandidate, CandidateDiscovery, SyncJob)
    return [list(model.objects.order_by("pk").values()) for model in models]


@pytest.fixture
def searches(respx_mock):
    """Answers by star ceiling; the developer's plan has one lowered query (20 to 200 stars)."""
    asked: list[str] = []
    found: dict[str, Any] = {
        "full": [repo_payload("org/popular", 101), repo_payload("org/both", 102)],
        "lowered": [repo_payload("org/both", 102), repo_payload("org/small", 103)],
        "extra": {},
        "status": 200,
    }

    def respond(request: httpx.Request) -> httpx.Response:
        asked.append(request.url.params["q"])
        items = found["lowered" if "stars:20..200" in asked[-1] else "full"]
        return httpx.Response(found["status"], json={"items": items, **found["extra"]})

    respx_mock.get(f"{API}/search/repositories").mock(side_effect=respond)
    found["asked"] = asked
    return found


def write(user, tmp_path: Path, compare: str) -> tuple[Path, Path]:
    sheet, key = tmp_path / "s.csv", tmp_path / "k.json"
    call_command("project_sheet", compare=compare, sheet=str(sheet), key=str(key), user_id=user.pk)
    return sheet, key


def test_stored_projects(user, developer, searches) -> None:
    add_candidate(developer, ready_repo(1, "org/pooled"))
    ready_repo(2, "org/stored")
    before = state()
    sheet = write_project_sheet(user.pk, "stored", timezone.now())
    assert sheet.key == {"org/pooled": SEARCHED, "org/stored": STORED}
    assert SEARCHED not in sheet.text and STORED not in sheet.text
    assert set(rows(sheet.text)[0]) == {
        "repository",
        "url",
        "description",
        "language",
        "topics",
        "grade",
        "note",
    }
    assert state() == before
    assert searches["asked"] == []


def test_pooled_projects_that_cannot_be_recommended_are_left_out(user, developer) -> None:
    add_candidate(developer, ready_repo(1, "org/pooled"))
    ready_repo(2, "org/stored")
    for github_id, change in ((3, {"is_eligible": False}), (4, {"lifecycle": "discovered"})):
        repo = ready_repo(github_id, f"org/left-out-{github_id}")
        Repository.objects.filter(pk=repo.pk).update(**change)
        add_candidate(developer, repo)
    sheet = write_project_sheet(user.pk, "stored", timezone.now())
    assert sheet.key == {"org/pooled": SEARCHED, "org/stored": STORED}


def test_no_stored_project(user, developer, tmp_path, capsys) -> None:
    add_candidate(developer, ready_repo(1, "org/pooled"))
    sheet, key = write(user, tmp_path, "stored")
    assert "no sheet written" in capsys.readouterr().out
    assert not sheet.exists() and not key.exists()


def test_star_ceilings(user, developer, searches) -> None:
    before = state()
    sheet = write_project_sheet(user.pk, "ceilings", timezone.now())
    assert sheet.key == {"org/popular": FULL, "org/small": LOWERED}  # org/both decides nothing
    assert len(searches["asked"]) == 2  # only the lowered query, with both ceilings
    assert {q.split(" archived")[0] for q in searches["asked"]} == {
        "topic:developer-tools language:Python"
    }
    assert state() == before


def test_finds_a_discovery_would_reject_are_left_out(user, developer, searches) -> None:
    searches["lowered"].append(repo_payload("org/fork", 104, fork=True))
    sheet = write_project_sheet(user.pk, "ceilings", timezone.now())
    assert "org/fork" not in sheet.key


def test_every_row_has_the_same_facts(user, developer, searches) -> None:
    sheet = write_project_sheet(user.pk, "ceilings", timezone.now())
    filled = [{k for k, v in row.items() if v} for row in rows(sheet.text)]
    assert filled[0] == filled[1] == {"repository", "url", "description", "language", "topics"}


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"extra": {"incomplete_results": True}}, "only in part"),
        ({"status": 422}, "a search failed"),
    ],
    ids=["incomplete", "refused"],
)
def test_failed_search_writes_nothing(user, developer, searches, tmp_path, change, message) -> None:
    searches.update(change)
    with pytest.raises(CommandError, match=message):
        write(user, tmp_path, "ceilings")
    assert list(tmp_path.iterdir()) == []


def test_graded_sheet(tmp_path, capsys) -> None:
    sheet, key = tmp_path / "s.csv", tmp_path / "k.json"
    names = {f"org/a{n}": SEARCHED for n in range(10)} | {f"org/b{n}": STORED for n in range(10)}
    key.write_text(json.dumps(names), encoding="utf-8")
    # 5 of 10 against 4 of 10: exactly the margin.
    good = {*(f"org/a{n}" for n in range(5)), *(f"org/b{n}" for n in range(4))}
    lines = "".join(f"{name},{2 if name in good else 0}\n" for name in names)
    sheet.write_text(f"repository,grade\n{lines}", encoding="utf-8")
    call_command("project_sheet", compare="stored", sheet=str(sheet), key=str(key), grades=True)
    output = capsys.readouterr().out
    assert f"{SEARCHED}: 50% relevant (10 graded)" in output
    assert f"{STORED}: 40% relevant (10 graded)" in output
    assert "cannot be told" in output and "lower): met." in output

    with pytest.raises(CommandError, match="is not a key"):
        call_command(
            "project_sheet", compare="ceilings", sheet=str(sheet), key=str(key), grades=True
        )


def test_refusals(user, developer, tmp_path) -> None:
    sheet, key = tmp_path / "s.csv", tmp_path / "k.json"
    given = {"compare": "stored", "sheet": str(sheet), "key": str(key), "user_id": user.pk}
    with pytest.raises(CommandError, match="--rows"):
        call_command("project_sheet", **given, rows=41)
    sheet.write_text("graded", encoding="utf-8")
    with pytest.raises(CommandError, match="may hold grades"):
        call_command("project_sheet", **given)
    assert sheet.read_text(encoding="utf-8") == "graded"
