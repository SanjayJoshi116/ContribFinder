import sys
from argparse import ArgumentParser
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError

from services.evaluation.judge import judge
from services.evaluation.sheet import SheetError


class Command(BaseCommand):
    help = (
        "Grade a judging sheet (benchmark_sheet, issue_sheet, project_sheet) one row at a time. "
        "Each grade is saved at once: stop at any time and go on later."
    )

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--sheet", required=True, metavar="PATH", help="The sheet (CSV).")

    def handle(self, *args: Any, **options: Any) -> None:
        if not sys.stdin.isatty():
            raise CommandError("judge_sheet asks questions: run it in a terminal.")
        try:
            left = judge(Path(options["sheet"]), input, self.stdout.write)
        except (EOFError, KeyboardInterrupt):
            self.stdout.write("\nStopped. Every grade given so far is saved.")
            return
        except (OSError, ValueError, SheetError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(f"{left} left." if left else "Every row has a grade.")
