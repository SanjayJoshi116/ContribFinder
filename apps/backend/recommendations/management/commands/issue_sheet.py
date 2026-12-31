from argparse import ArgumentParser
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from services.evaluation.blind import answer_text, check_paths, read_grades, read_key, save
from services.evaluation.issue_sheet import BEFORE, NOW, SIDES, write_issue_sheet
from services.evaluation.sheet import SheetError
from services.ranking.service import NoScoringConfig


class Command(BaseCommand):
    help = (
        "Write a blind sheet (CSV) of issues, those stored with a user's recommendations and "
        "those the running code would choose, or evaluate a graded one. Reads stored data only."
    )

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--sheet", required=True, metavar="PATH", help="The sheet (CSV).")
        parser.add_argument("--key", required=True, metavar="PATH", help="Its key (JSON).")
        mode = parser.add_mutually_exclusive_group(required=True)
        mode.add_argument("--user-id", type=int, help="Write a sheet for this user.")
        mode.add_argument("--grades", action="store_true", help="Evaluate the graded sheet.")
        parser.add_argument("--seed", type=int, default=0, help="Seed of the random order.")

    def handle(self, *args: Any, **options: Any) -> None:
        sheet, key = Path(options["sheet"]), Path(options["key"])
        try:
            if options["grades"]:
                self._evaluate(sheet, key)
            else:
                self._write(sheet, key, options["user_id"], options["seed"])
        except (OSError, ValueError, SheetError, NoScoringConfig) as exc:
            raise CommandError(str(exc)) from exc

    def _write(self, sheet: Path, key: Path, user_id: int, seed: int) -> None:
        check_paths(sheet, key)
        result = write_issue_sheet(user_id, timezone.now(), seed)
        if result.left_out:
            self.stdout.write(
                f"Projects left out, because their issues changed since the list was made: "
                f"{result.left_out}."
            )
        if not result.key:
            self.stdout.write("No issue is left that only one side chose: no sheet written.")
            return
        save(result, sheet, key)
        self.stdout.write(
            f"Sheet with {len(result.key)} issues written to {sheet}. Fill the grade column "
            "without opening the key, then run this command with --grades."
        )

    def _evaluate(self, sheet: Path, key: Path) -> None:
        text = sheet.read_text(encoding="utf-8-sig")
        grades = read_grades(text, "issue", read_key(key, SIDES))
        for side in SIDES:
            found = grades[side]
            shown = f"mean {sum(found) / len(found):.2f}" if found else "no grades"
            self.stdout.write(f"{side}: {shown} ({len(found)} graded)")
        self.stdout.write(answer_text(grades[BEFORE], grades[NOW]))
