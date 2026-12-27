from argparse import ArgumentParser
from typing import Any

from django.core.management.base import BaseCommand

from core.reports import (
    add_report_arguments,
    share_text,
    window_start,
    window_text,
    write_json,
)
from services.github import usage_report


class Command(BaseCommand):
    help = (
        "Report what finished syncs, discovery runs and keyword searches cost in GitHub "
        "requests. Aggregates only; changes no stored data."
    )

    def add_arguments(self, parser: ArgumentParser) -> None:
        add_report_arguments(parser)

    def handle(self, *args: Any, **options: Any) -> None:
        since_days = options["since"]
        since = window_start(since_days)
        report = usage_report.build(usage_report.load(since))

        self.stdout.write(f"GitHub requests per finished job, {window_text(since_days)}")
        if not any(figures["jobs"] for figures in report.values()):
            self.stdout.write("No recorded usage.")
        for job_type, figures in report.items():
            self._print(job_type, figures)
        if options["json"]:
            data = {"since_days": since_days, "job_types": report}
            write_json(options["json"], data, what="Report")
            self.stdout.write(f"Report written to {options['json']}")

    def _print(self, job_type: str, figures: dict[str, Any]) -> None:
        self.stdout.write(
            f"\n{job_type}: {figures['jobs']} jobs, "
            f"{figures['jobs_without_usage']} without recorded usage"
        )
        if not figures["jobs"]:
            return
        remaining = figures["lowest_remaining"].items()
        for line in (
            f"requests: median {figures['requests_median']:g}, "
            f"90th percentile {figures['requests_p90']}, "
            f"maximum {figures['requests_max']}, total {figures['requests_total']}",
            "unchanged (304) of conditional: "
            f"own cache {share_text(figures['own_unchanged_share'])}, "
            f"shared cache {share_text(figures['shared_unchanged_share'])}",
            f"repeated {figures['repeats']}, rate-limited {figures['rate_limited_requests']} "
            f"(in {figures['rate_limited_jobs']} jobs)",
            "lowest remaining quota: "
            + (", ".join(f"{kind} {value}" for kind, value in remaining) or "-")
            + " (shared with the user's other tools)",
        ):
            self.stdout.write(f"  {line}")
