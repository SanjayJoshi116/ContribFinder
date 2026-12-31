"""Judging a sheet in the terminal (change judge-in-terminal)."""

import csv
import io
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from django.core.management import CommandError, call_command

from services.evaluation import judge as judging
from services.evaluation.judge import judge
from services.evaluation.sheet import SheetError, import_sheet, read_sheet, write_sheet

from .test_evaluation_sheet import export

ISSUES = (
    "\ufeff# Judge each issue\n"
    "issue,title,url,grade,note\n"
    'a/b#1,"Two\nlines",https://x/1,,mine\n'
    "a/b#2,\x1b[31mRed\x07,https://x/2,,\n"
    "a/b#3,Plain,https://x/3,2,\n"
)


@pytest.fixture
def sheet(tmp_path: Path) -> Path:
    path = tmp_path / "issues.csv"
    path.write_bytes(ISSUES.encode("utf-8"))
    return path


def answers(*given: str) -> Callable[[str], str]:
    left = iter(given)
    return lambda prompt: next(left)


def grades(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8-sig").split("\n", 1)[1]
    return {row["issue"]: row["grade"] for row in csv.DictReader(io.StringIO(lines))}


def test_stop_and_go_on(sheet: Path) -> None:
    shown: list[str] = []
    assert judge(sheet, answers("1", "q"), shown.append) == 1
    assert sorted(grades(sheet).values()) == ["", "1", "2"]
    assert "# Judge each issue" in shown[0]

    shown.clear()
    assert judge(sheet, answers("0"), shown.append) == 0
    assert sorted(grades(sheet).values()) == ["0", "1", "2"]
    assert "1 left" in shown[1]


def test_the_rest_of_the_sheet_stays(sheet: Path) -> None:
    judge(sheet, answers("1", "1"), lambda text: None)
    expected = ISSUES.replace("https://x/1,,mine", "https://x/1,1,mine")
    assert sheet.read_bytes().decode("utf-8") == expected.replace("https://x/2,,", "https://x/2,1,")


def test_windows_line_ends_stay(sheet: Path) -> None:
    sheet.write_bytes(b"# guide\r\nissue,title,url,grade,note\r\na/b#1,t,u,,\r\n")
    judge(sheet, answers("1"), lambda text: None)
    assert sheet.read_bytes() == b"# guide\r\nissue,title,url,grade,note\r\na/b#1,t,u,1,\r\n"


def test_wrong_key_and_later_write_nothing(sheet: Path) -> None:
    before = sheet.read_bytes()
    assert judge(sheet, answers("5", "x", "", ""), lambda text: None) == 2
    assert sheet.read_bytes() == before


def test_back_shows_the_grade_and_replaces_it(sheet: Path) -> None:
    shown: list[str] = []
    judge(sheet, answers("0", "b", "2", "q"), shown.append)
    assert "grade: 0" in shown[3]
    assert sorted(grades(sheet).values()) == ["", "2", "2"]


def test_the_same_order_on_every_start(sheet: Path) -> None:
    first: list[str] = []
    second: list[str] = []
    judge(sheet, answers("", ""), first.append)
    judge(sheet, answers("", ""), second.append)
    assert first == second


def test_control_characters_are_not_shown(sheet: Path) -> None:
    shown: list[str] = []
    judge(sheet, answers("", ""), shown.append)
    text = "".join(shown)
    assert "[31mRed" in text and "Two lines" in text
    assert "\x1b" not in text and "\x07" not in text


def test_changed_by_something_else(sheet: Path) -> None:
    def ask(prompt: str) -> str:
        sheet.write_bytes(b"from a spreadsheet")
        return "1"

    with pytest.raises(SheetError, match="changed by something else"):
        judge(sheet, ask, lambda text: None)
    assert sheet.read_bytes() == b"from a spreadsheet"


def test_locked_file_asks_the_same_row_again(sheet: Path, monkeypatch) -> None:
    before = sheet.read_bytes()

    def locked(path: Path, text: str) -> None:
        raise PermissionError("in use")

    monkeypatch.setattr(judging, "replace_file", locked)
    shown: list[str] = []
    assert judge(sheet, answers("1", "q"), shown.append) == 2
    assert "Not saved" in shown[2]
    assert shown[1] == shown[3]
    assert sheet.read_bytes() == before


def test_a_project_sheet_imports_as_before(tmp_path: Path) -> None:
    path = tmp_path / "real-a.csv"
    path.write_text(write_sheet(export()), encoding="utf-8-sig")
    judge(path, answers("2", "2"), lambda text: None)
    found = read_sheet(path.read_text(encoding="utf-8-sig"))
    assert found == {"bench/django-kit": "2", "bench/go-proxy": "2"}
    assert import_sheet(export(), found)["developers"][0]["kind"] == "real"


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("", "no judging sheet"),
        ("name,grade\nx,1\n", "no judging sheet"),
        ("issue,title\nx,1\n", "grade columns"),
        ("issue,grade\nx,7\n", "is not 0, 1 or 2"),
        ("issue,grade\nx,1\nx,1\n", "more than once"),
    ],
)
def test_no_judging_sheet(tmp_path: Path, text: str, message: str) -> None:
    path = tmp_path / "x.csv"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(SheetError, match=message):
        judge(path, answers(), lambda text: None)


def command(sheet: Path, monkeypatch, ask: Callable[[str], Any], tty: bool = True) -> None:
    monkeypatch.setattr("sys.stdin.isatty", lambda: tty, raising=False)
    monkeypatch.setattr("builtins.input", ask)
    call_command("judge_sheet", sheet=str(sheet))


def test_command(sheet: Path, monkeypatch, capsys) -> None:
    command(sheet, monkeypatch, answers("1", "1"))
    assert "Every row has a grade." in capsys.readouterr().out


def test_command_interrupted(sheet: Path, monkeypatch, capsys) -> None:
    def ask(prompt: str) -> str:
        raise KeyboardInterrupt

    command(sheet, monkeypatch, ask)
    assert "Stopped" in capsys.readouterr().out


def test_command_needs_a_terminal(sheet: Path, monkeypatch) -> None:
    with pytest.raises(CommandError, match="in a terminal"):
        command(sheet, monkeypatch, answers(), tty=False)
