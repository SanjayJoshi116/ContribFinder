"""What management commands share: JSON files (reports, exports, benchmarks, e2e sessions) and the
options of the report commands."""

import json
import os
import tempfile
from argparse import ArgumentParser
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from django.core.management.base import CommandError
from django.utils import timezone


def json_text(data: Any) -> str:
    """Indented JSON with non-ASCII text kept as-is and a trailing newline."""
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def replace_file(path: Path, text: str) -> None:
    """Write `text` as UTF-8, with its line ends as they are, through a temporary file in the same
    folder: an interrupted write leaves the old file whole. Creates parent folders."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def write_json(out: Path | str, data: Any, *, what: str) -> None:
    """Write `data` to `out` as UTF-8, creating parent folders. `what` names the file in the
    error ("Report", "Benchmark", ...) when the write fails. Serialized before any file is
    touched and written through a temporary file in the same folder, then swapped in: an
    interrupted write leaves the old file whole."""
    try:
        text = json_text(data)
    except (TypeError, ValueError) as exc:
        raise CommandError(f"{what} not written to {out}: {exc}") from exc
    try:
        replace_file(Path(out), text)
    except OSError as exc:
        raise CommandError(f"{what} not written to {out}: {exc}") from exc


def add_report_arguments(parser: ArgumentParser) -> None:
    parser.add_argument("--since", type=int, metavar="DAYS", help="Default: all time.")
    parser.add_argument("--json", metavar="OUT", help="Also write the report here.")


def window_start(since_days: int | None) -> datetime | None:
    """The start of the ``--since`` window; None for all time."""
    if since_days is None:
        return None
    if since_days < 1:
        raise CommandError("--since must be at least 1 day.")
    return timezone.now() - timedelta(days=since_days)


def window_text(since_days: int | None) -> str:
    return f"last {since_days} days" if since_days else "all time"


def share_text(value: float | None) -> str:
    return "-" if value is None else f"{value:.4f}"
