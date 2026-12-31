"""Blind judging sheets and judgment import (benchmark-real-judgments, group 2)."""

import csv
import io
import json
from io import StringIO
from typing import Any

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from services.evaluation.sheet import (
    COLUMNS,
    JUDGED,
    SheetError,
    import_sheet,
    read_sheet,
    write_sheet,
)

from .test_evaluation_dataset import minimal


def export() -> dict[str, Any]:
    """An unjudged one-developer export, as export_benchmark_developer writes it."""
    raw = minimal()
    raw["developers"][0]["judgments"] = {}
    return raw


def filled(text: str, grades: dict[str, str]) -> str:
    lines = []
    for line in text.splitlines():
        for name, grade in grades.items():
            if line.startswith(f"{name},"):
                line = line[: line.rindex(",,")] + f",{grade},"
        lines.append(line)
    return "\n".join(lines) + "\n"


def test_sheet_is_blind_and_alphabetical() -> None:
    text = write_sheet(export())
    rows = [line for line in text.splitlines() if not line.startswith("#")]
    assert rows[0] == ",".join(COLUMNS)
    assert [r.split(",")[0] for r in rows[1:]] == ["bench/django-kit", "bench/go-proxy"]
    lowered = text.lower()
    for word in ("score", "rank", "strong", "partial", "reason", "signal", "confidence"):
        assert word not in lowered
    for profile_value in ("0.9", "0.7", "intermediate", "web-development", "dev-a's"):
        assert profile_value not in rows[1] + rows[2]
    assert "Python 100%" in text and "CONTRIBUTING" in text and "recently_active" in text
    assert rows[1].endswith(",1,,")  # one eligible issue, empty grade and note


def test_round_trip_sets_judgments_and_kind() -> None:
    sheet = write_sheet(export())
    grades = read_sheet("﻿" + filled(sheet, {"bench/django-kit": "2"}))
    assert grades == {"bench/django-kit": "2", "bench/go-proxy": ""}
    judged = import_sheet(export(), grades)
    developer = judged["developers"][0]
    assert developer["judgments"] == {"bench/django-kit": 2} and developer["kind"] == "real"
    assert developer["description"] == JUDGED and judged["description"] == JUDGED


def sheet_rows(text: str) -> list[list[str]]:
    """The header and data rows of a written sheet, as a CSV reader reads them."""
    lines = text.splitlines(keepends=True)
    body = "".join(line for line in lines if not line.startswith("#"))
    return list(csv.reader(io.StringIO(body)))


def test_formula_like_text_is_quoted_and_still_imports() -> None:
    raw = export()
    raw["repositories"]["bench/django-kit"]["description"] = '=HYPERLINK("https://example.com")'
    sheet = write_sheet(raw)
    rows = sheet_rows(sheet)
    assert rows[1][2] == '\'=HYPERLINK("https://example.com")'
    judged = import_sheet(raw, read_sheet(filled(sheet, {"bench/django-kit": "2"})))
    assert judged["developers"][0]["judgments"] == {"bench/django-kit": 2}


def test_normal_text_is_unchanged() -> None:
    rows = sheet_rows(write_sheet(export()))
    assert rows[1][2] == "Django forms toolkit"
    assert rows[1][3] == "Python 100%"


@pytest.mark.parametrize("start", ["=", "+", "-", "@", "\t", "\r"])
def test_every_formula_start_is_quoted(start: str) -> None:
    raw = export()
    raw["repositories"]["bench/django-kit"]["description"] = f"{start}1"
    assert sheet_rows(write_sheet(raw))[1][2] == f"'{start}1"


def test_candidate_missing_from_the_catalog() -> None:
    raw = export()
    del raw["repositories"]["bench/go-proxy"]
    with pytest.raises(SheetError, match="bench/go-proxy"):
        write_sheet(raw)
    raw["repositories"] = []
    with pytest.raises(SheetError, match="repositories must be a JSON object"):
        write_sheet(raw)


def test_hash_line_inside_a_quoted_description() -> None:
    raw = export()
    raw["repositories"]["bench/django-kit"]["description"] = "Forms toolkit\n# not a guide line"
    sheet = write_sheet(raw)
    assert '"Forms toolkit\n# not a guide line"' in sheet
    lines = sheet.splitlines()
    graded = [line.replace(",1,,", ",1,2,") if line.endswith(",1,,") else line for line in lines]
    grades = read_sheet("\n".join(graded) + "\n")
    assert grades == {"bench/django-kit": "2", "bench/go-proxy": ""}


def test_trailing_blank_rows_are_ignored() -> None:
    sheet = filled(write_sheet(export()), {"bench/django-kit": "1"})
    grades = read_sheet(sheet + ",,,,,,,,,\n,,,,,,,,,\n\n")
    assert grades == {"bench/django-kit": "1", "bench/go-proxy": ""}


def test_repeated_repository() -> None:
    sheet = write_sheet(export())
    repeated = sheet + "bench/go-proxy,,,,,,,,1,\n"
    with pytest.raises(SheetError, match="Row 8: bench/go-proxy is listed more than once"):
        read_sheet(repeated)


def test_grade_without_repository() -> None:
    sheet = write_sheet(export())
    with pytest.raises(SheetError, match="Row 8: a grade or note but no repository"):
        read_sheet(sheet + ",,,,,,,,2,\n")
    with pytest.raises(SheetError, match="Row 8"):
        read_sheet(sheet + ",,,,,,,,,see above\n")


def test_sheet_with_missing_byte_counts(tmp_path) -> None:
    raw = export()
    raw["repositories"]["bench/go-proxy"]["languages"] = [["Go", None], ["Shell", None]]
    raw["repositories"]["bench/django-kit"]["languages"] = [["Python", 300], ["HTML", None]]
    text = write_sheet(raw)
    assert "Go; Shell" in text and "Python 100%; HTML 0%" in text
    exported = tmp_path / "real-a.json"
    exported.write_text(json.dumps(raw), encoding="utf-8")
    sheet = tmp_path / "real-a.csv"
    call_command(
        "benchmark_sheet", "--export", str(exported), "--out", str(sheet), stdout=StringIO()
    )
    assert "Go; Shell" in sheet.read_text(encoding="utf-8-sig")


@pytest.mark.parametrize(
    ("grades", "message"),
    [
        ({"bench/unknown": "1"}, "Row bench/unknown: not a candidate"),
        ({"bench/django-kit": "3"}, "grade must be 0, 1, 2 or blank, got '3'"),
        ({"bench/django-kit": "yes"}, "got 'yes'"),
        ({"bench/django-kit": "0", "bench/go-proxy": ""}, "No row is graded 1 or 2"),
    ],
)
def test_import_errors(grades: dict[str, str], message: str) -> None:
    with pytest.raises(SheetError, match=message):
        import_sheet(export(), grades)


def test_commands_write_nothing_on_error(tmp_path) -> None:
    exported = tmp_path / "real-a.json"
    exported.write_text(json.dumps(export()), encoding="utf-8")
    sheet = tmp_path / "judging" / "real-a.csv"  # folder created on write
    call_command(
        "benchmark_sheet", "--export", str(exported), "--out", str(sheet), stdout=StringIO()
    )
    assert sheet.read_bytes().startswith(b"\xef\xbb\xbf")  # BOM for spreadsheet apps

    before = exported.read_text(encoding="utf-8")
    sheet.write_text(
        filled(sheet.read_text(encoding="utf-8-sig"), {"bench/django-kit": "5"}), encoding="utf-8"
    )
    with pytest.raises(CommandError, match="not imported"):
        call_command("import_judgments", "--export", str(exported), "--sheet", str(sheet))
    assert exported.read_text(encoding="utf-8") == before

    sheet.write_text(filled(write_sheet(export()), {"bench/django-kit": "1"}), encoding="utf-8")
    out = StringIO()
    call_command("import_judgments", "--export", str(exported), "--sheet", str(sheet), stdout=out)
    assert "Imported 1 of 2 judgments (1 relevant)" in out.getvalue()
    assert json.loads(exported.read_text(encoding="utf-8"))["developers"][0]["kind"] == "real"


def test_a_graded_sheet_is_never_overwritten(tmp_path) -> None:
    exported, sheet = tmp_path / "real-a.json", tmp_path / "real-a.csv"
    exported.write_text(json.dumps(export()), encoding="utf-8")
    sheet.write_text("graded", encoding="utf-8")
    with pytest.raises(CommandError, match="may hold grades"):
        call_command("benchmark_sheet", "--export", str(exported), "--out", str(sheet))
    assert sheet.read_text(encoding="utf-8") == "graded"
