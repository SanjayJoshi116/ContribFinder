import json
from argparse import ArgumentParser
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from core.reports import write_json
from services.evaluation.issue_sheet import SIDES, read_grades, write_issue_sheet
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
        if sheet.exists():
            raise CommandError(f"{sheet} exists: it may hold grades. Choose another name.")
        if key.exists():
            raise CommandError(f"{key} exists: another sheet may need it. Choose another name.")
        result = write_issue_sheet(user_id, timezone.now(), seed)
        if result is None:
            self.stdout.write("Both sides chose the same issues: no sheet written.")
            return
        write_json(key, result.key, what="Key")
        sheet.parent.mkdir(parents=True, exist_ok=True)
        sheet.write_text(result.text, encoding="utf-8-sig")
        self.stdout.write(
            f"Sheet with {len(result.key)} issues written to {sheet}. Fill the grade column "
            "without opening the key, then run this command with --grades."
        )

    def _evaluate(self, sheet: Path, key: Path) -> None:
        sides = json.loads(key.read_text(encoding="utf-8"))
        means = read_grades(sheet.read_text(encoding="utf-8-sig"), sides)
        for side in SIDES:
            mean, count = means.get(side, (None, 0))
            shown = "no grades" if mean is None else f"mean {mean:.2f}"
            self.stdout.write(f"{side}: {shown} ({count} graded)")
