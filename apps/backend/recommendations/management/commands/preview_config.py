from argparse import ArgumentParser
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from core.reports import write_json
from developers.models import DeveloperProfile
from jobs.models import ACTIVE_STATUSES, SyncJob
from recommendations.models import MatchLabel
from services.evaluation.preview import MIN_MOVE, Change, preview
from services.evaluation.runner import ConfigError, active_config, file_config, stored_config


class Command(BaseCommand):
    help = (
        "Show what another scoring configuration would change in one user's recommendations. "
        "Reads stored data only and decides nothing: evaluate_ranking does."
    )

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--user-id", type=int, required=True)
        new = parser.add_mutually_exclusive_group(required=True)
        new.add_argument("--config", metavar="VERSION", help="Stored configuration to preview.")
        new.add_argument(
            "--config-file", metavar="PATH", help="Or an unsaved one: JSON with weights and params."
        )
        parser.add_argument(
            "--against", metavar="VERSION", help="Stored configuration. Default: the active one."
        )
        parser.add_argument("--json", metavar="OUT", help="Also write the comparison here.")

    def handle(self, *args: Any, **options: Any) -> None:
        try:
            old = stored_config(options["against"]) if options["against"] else active_config()
            new = (
                stored_config(options["config"])
                if options["config"]
                else file_config(options["config_file"])
            )
        except ConfigError as exc:
            raise CommandError(str(exc)) from exc
        user_id = options["user_id"]
        profile = DeveloperProfile.objects.filter(user_id=user_id).first()
        if profile is None:
            raise CommandError(f"No analyzed profile for user {user_id}.")
        if SyncJob.objects.filter(user_id=user_id, status__in=ACTIVE_STATUSES).exists():
            self.stdout.write(
                "A background job of this user is active: the lists may mix two states."
            )

        result = preview(profile, old, new, settings.RECOMMENDATIONS_TOP_N, timezone.now())
        for label, counts in ((old.label, result.labels_before), (new.label, result.labels_after)):
            shown = ", ".join(f"{counts.get(name, 0)} {name}" for name in MatchLabel.values)
            self.stdout.write(f"{label}: {sum(counts.values())} projects ({shown})")
        if result.equal:
            self.stdout.write("The lists are equal.")
        self._print("Enter", result.entering)
        self._print("Leave", result.leaving)
        self._print("Label changes", result.relabeled)
        self._print(f"Move by {MIN_MOVE} places or more", result.moved)
        if result.smaller_moves:
            self.stdout.write(f"Move by fewer places: {result.smaller_moves}")
        self.stdout.write(
            "This is one user's list. Only evaluate_ranking decides whether a configuration is "
            "an improvement."
        )
        if options["json"]:
            body = {"before": old.label, "after": new.label, **result.as_dict()}
            write_json(options["json"], body, what="Comparison")
            self.stdout.write(f"Comparison written to {options['json']}")

    def _print(self, title: str, changes: list[Change]) -> None:
        if not changes:
            return
        self.stdout.write(f"{title}: {len(changes)}")
        for c in changes:
            places = f"{c.before or '-'} -> {c.after or '-'}"
            labels = c.label_after or c.label_before
            if c.label_before and c.label_after and c.label_before != c.label_after:
                labels = f"{c.label_before} -> {c.label_after}"
            self.stdout.write(f"  {places:>9}  {c.name}  {labels}  ({c.why})")
