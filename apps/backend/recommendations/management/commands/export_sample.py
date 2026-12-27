from typing import Any

from django.core.management.base import BaseCommand, CommandError

from core.reports import write_json
from services.evaluation import sample
from services.evaluation.runner import ConfigError


class Command(BaseCommand):
    help = (
        "Rewrite the public sample page's content from an invented benchmark persona. Run it "
        "after a change of reason texts or ranking, and commit the file."
    )

    def handle(self, *args: Any, **options: Any) -> None:
        try:
            data = sample.current()
        except (ConfigError, sample.SampleError) as exc:
            raise CommandError(str(exc)) from exc
        write_json(sample.SAMPLE_FILE, data, what="Sample")
        self.stdout.write(f"Wrote {len(data['matches'])} matches to {sample.SAMPLE_FILE}")
