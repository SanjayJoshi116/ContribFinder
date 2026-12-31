"""Judging a sheet row by row (spec: recommendation-evaluation "Judging a sheet in the terminal";
change judge-in-terminal). The sheet itself is the only state: a row with a grade is done."""

from __future__ import annotations

import csv
import io
import random
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from core.reports import replace_file

from .sheet import GRADE_TEXTS, SheetError, graded_rows, split_guide

NAME_COLUMNS = ("repository", "issue")  # what a sheet the project writes is about
MAX_TEXT = 600  # characters of one cell shown
PROMPT = "0, 1 or 2 (Enter = later, b = back, q = stop): "


@dataclass
class OpenSheet:
    guide: str  # everything before the header, with the byte order mark
    columns: list[str]
    rows: list[list[str]]
    newline: str
    name: int  # index of the name column
    grade: int

    def text(self) -> str:
        out = io.StringIO()
        writer = csv.writer(out, lineterminator=self.newline)
        writer.writerow(self.columns)
        writer.writerows(self.rows)
        return self.guide + out.getvalue()


def parse(text: str) -> OpenSheet:
    guide, body = split_guide(text)
    rows = list(csv.reader(io.StringIO(body)))
    columns = rows[0] if rows else []
    column = next((name for name in NAME_COLUMNS if name in columns), None)
    if column is None:
        raise SheetError("This is no judging sheet: it has no repository or issue column.")
    list(graded_rows(text, column))  # refuses repeated and unnamed rows and bad grades
    width = len(columns)
    return OpenSheet(
        guide=guide,
        columns=columns,
        rows=[row + [""] * (width - len(row)) for row in rows[1:]],
        newline="\r\n" if body.partition("\n")[0].endswith("\r") else "\n",
        name=columns.index(column),
        grade=columns.index("grade"),
    )


def _plain(text: str) -> str:
    """Text from GitHub on one line, without characters a terminal obeys."""
    words = "".join(c if c.isprintable() else " " for c in text).split()
    return " ".join(words)[:MAX_TEXT]


def _describe(sheet: OpenSheet, row: list[str]) -> str:
    lines = [_plain(row[sheet.name])]
    for column, value in zip(sheet.columns, row, strict=False):
        if value.strip() and column not in (sheet.columns[sheet.name], "note"):
            lines.append(f"  {column}: {_plain(value)}")
    return "\n".join(lines)


def judge(path: Path, ask: Callable[[str], str], show: Callable[[str], object]) -> int:
    """Ask for the grade of each row without one and save it at once. Returns how many rows are
    left. Raises ``SheetError`` for a file that is no sheet or was changed meanwhile."""
    raw = path.read_bytes()
    sheet = parse(raw.decode("utf-8"))
    named = [row for row in sheet.rows if row[sheet.name].strip()]
    # Random, so that a sheet judged in part is no alphabetical part; the same on every start.
    order = sorted(named, key=lambda row: row[sheet.name])
    random.Random("\n".join(row[sheet.name] for row in order)).shuffle(order)  # noqa: S311

    def ungraded() -> list[list[str]]:
        return [row for row in order if not row[sheet.grade].strip()]

    todo = ungraded()
    show(sheet.guide.lstrip("\ufeff").strip())
    position = 0
    while position < len(todo):
        row = todo[position]
        show(f"\n{len(ungraded())} left\n{_describe(sheet, row)}")
        while (answer := ask(PROMPT).strip().lower()) not in {"", "b", "q", *GRADE_TEXTS}:
            pass
        if answer == "q":
            break
        if answer == "b":
            position = max(0, position - 1)
            continue
        if answer:
            before, row[sheet.grade] = row[sheet.grade], answer
            text = sheet.text()
            try:
                if path.read_bytes() != raw:
                    raise SheetError(f"{path} was changed by something else; start again.")
                replace_file(path, text)
            except OSError as exc:
                row[sheet.grade] = before
                show(f"Not saved, is the sheet open elsewhere? {exc}")
                continue
            raw = text.encode("utf-8")
        position += 1
    return len(ungraded())
