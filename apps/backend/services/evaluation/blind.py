"""What every blind comparison shares (spec: recommendation-evaluation "Blind issue sheet", "Blind
project sheet"; change blind-sheets-that-decide): two sides are mixed into one sheet, a separate
key names the side of each row, and the grades of both sides are compared."""

from __future__ import annotations

import json
import random
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from core.reports import write_json
from developers.models import DeveloperProfile

from .bootstrap import independent
from .sheet import SheetError, graded_rows, refuse_existing, save_sheet


@dataclass(frozen=True)
class BlindSheet:
    text: str  # CSV without the sides
    key: dict[str, str]  # row name -> side; empty when there is nothing to compare


def mix(sides: Mapping[str, Sequence[int]], rows: int, seed: int) -> dict[int, str]:
    """Up to ``rows`` ids with their side, in the order of the sheet: evenly from the sides, one
    with fewer leaves its rows to the other. The same input and seed give the same order."""
    rng = random.Random(seed)  # noqa: S311 - a reproducible order, no secret
    queues = {side: rng.sample(sorted(ids), len(ids)) for side, ids in sides.items()}
    picked: dict[int, str] = {}
    while len(picked) < rows and any(queues.values()):
        for side, queue in queues.items():
            if queue and len(picked) < rows:
                picked[queue.pop()] = side
    order = sorted(picked)
    rng.shuffle(order)
    return {pk: picked[pk] for pk in order}


def analyzed_profile(user_id: int) -> DeveloperProfile:
    analyzed = DeveloperProfile.objects.filter(user_id=user_id, analyzed_at__isnull=False)
    profile = analyzed.select_related("user").first()
    if profile is None:
        raise SheetError(f"User {user_id} has no analyzed developer profile.")
    return profile


def skills_line(names: Iterable[str]) -> str:
    """What the judge is told about the developer."""
    return f"technologies in the profile: {', '.join(sorted(names))}"


def save(result: BlindSheet, sheet: Path, key: Path) -> None:
    write_json(key, result.key, what="Key")
    save_sheet(sheet, result.text)


def check_paths(sheet: Path, key: Path) -> None:
    refuse_existing(sheet)
    if key.exists():
        raise SheetError(f"{key} exists: another sheet may need it. Choose another name.")


def read_key(path: Path, sides: Sequence[str]) -> dict[str, str]:
    key = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(key, dict) or not set(key.values()) <= set(sides):
        raise SheetError(f"{path} is not a key with the sides {', '.join(sides)}.")
    return key


def read_grades(text: str, column: str, key: Mapping[str, str]) -> defaultdict[str, list[int]]:
    """``{side: grades}`` of a filled sheet. Raises ``SheetError`` naming the row for a name not in
    ``key`` or a bad grade."""
    grades: defaultdict[str, list[int]] = defaultdict(list)
    for line, name, grade in graded_rows(text, column):
        if name not in key:
            raise SheetError(f"Row {line}: {name} is not in the key.")
        if grade:
            grades[key[name]].append(int(grade))
    return grades


def answer_text(old: Sequence[float], new: Sequence[float]) -> str:
    """The difference of the means (new minus old) with its interval, and the answer."""
    if not old or not new:
        return "The new side cannot be told from the old one: a side has no grades."
    found = independent(old, new)
    text = {"better": "is better", "worse": "is worse"}.get(
        found.answer, "cannot be told from the old one"
    )
    return (
        f"difference {found.diff:+.2f}, 95% interval [{found.low:+.2f}, {found.high:+.2f}]\n"
        f"The new side {text}."
    )
