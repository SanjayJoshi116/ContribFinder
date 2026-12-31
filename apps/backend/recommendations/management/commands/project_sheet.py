from argparse import ArgumentParser
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from services.evaluation.blind import answer_text, check_paths, read_grades, read_key, save
from services.evaluation.project_sheet import (
    COMPARISONS,
    MARGIN,
    MAX_PER_SIDE,
    margin_met,
    relevant,
    write_project_sheet,
)
from services.evaluation.sheet import SheetError
from services.github.errors import GitHubError
from services.ranking.service import NoScoringConfig


class Command(BaseCommand):
    help = (
        "Write a blind sheet (CSV) of projects a discovery finds in two ways, or evaluate a graded "
        "one. 'stored' reads stored data only; 'ceilings' asks GitHub with the user's access. "
        "The pool never changes."
    )

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--compare", required=True, choices=sorted(COMPARISONS))
        parser.add_argument("--sheet", required=True, metavar="PATH", help="The sheet (CSV).")
        parser.add_argument("--key", required=True, metavar="PATH", help="Its key (JSON).")
        mode = parser.add_mutually_exclusive_group(required=True)
        mode.add_argument("--user-id", type=int, help="Write a sheet for this user.")
        mode.add_argument("--grades", action="store_true", help="Evaluate the graded sheet.")
        parser.add_argument("--rows", type=int, default=20, help="Projects per side, at most 40.")
        parser.add_argument("--seed", type=int, default=0, help="Seed of the choice and order.")

    def handle(self, *args: Any, **options: Any) -> None:
        sheet, key = Path(options["sheet"]), Path(options["key"])
        try:
            if options["grades"]:
                self._evaluate(sheet, key, options["compare"])
            else:
                self._write(sheet, key, options)
        except (OSError, ValueError, SheetError, NoScoringConfig) as exc:
            raise CommandError(str(exc)) from exc
        except GitHubError as exc:
            raise CommandError(f"No sheet written, a search failed: {exc}") from exc

    def _write(self, sheet: Path, key: Path, options: dict[str, Any]) -> None:
        if not 1 <= options["rows"] <= MAX_PER_SIDE:
            raise CommandError(f"--rows must be between 1 and {MAX_PER_SIDE}.")
        check_paths(sheet, key)
        result = write_project_sheet(
            options["user_id"],
            options["compare"],
            timezone.now(),
            rows=options["rows"],
            seed=options["seed"],
        )
        if not result.key:
            self.stdout.write("One side has no project of its own: no sheet written.")
            return
        save(result, sheet, key)
        self.stdout.write(
            f"Sheet with {len(result.key)} projects written to {sheet}. Fill the grade column "
            "without opening the key, then run this command with --grades."
        )

    def _evaluate(self, sheet: Path, key: Path, comparison: str) -> None:
        chosen = COMPARISONS[comparison]
        text = sheet.read_text(encoding="utf-8-sig")
        grades = read_grades(text, "repository", read_key(key, (chosen.old, chosen.new)))
        old, new = relevant(grades[chosen.old]), relevant(grades[chosen.new])
        for side, found in ((chosen.old, old), (chosen.new, new)):
            shown = f"{sum(found) / len(found):.0%} relevant" if found else "no grades"
            self.stdout.write(f"{side}: {shown} ({len(found)} graded)")
        self.stdout.write(answer_text(old, new))
        if old and new:
            met = "met" if margin_met(old, new) else "not met"
            self.stdout.write(f"Rule of the change (at most {MARGIN:.0%} lower): {met}.")
