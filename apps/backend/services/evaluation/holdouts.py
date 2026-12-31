"""Which holdout was used for what (spec: recommendation-evaluation "Record of holdout uses"; change
holdout-record). A holdout says something only the first time it is looked at."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from typing import Any

from django.utils import timezone

from core.reports import write_json

from .dataset import DATASETS_DIR, DatasetError, read_json
from .runner import DEFAULT_TOLERANCE, ConfigSpec, Report, active_config, drops

USES = DATASETS_DIR / "holdout-uses.json"
PREFIX = "holdout-"


class HoldoutError(Exception):
    pass


def uses() -> list[dict[str, Any]]:
    found = read_json(USES)
    if not isinstance(found, list) or not all(isinstance(use, dict) for use in found):
        raise DatasetError([f"{USES}: must be a list of objects"])
    return found


def fingerprint(spec: ConfigSpec) -> str:
    """Of weights and params: a version of the same name in another database can differ."""
    values = {"weights": dict(spec.weights), "params": dict(spec.params)}
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


def _is_use(use: dict[str, Any], candidate: ConfigSpec, active: ConfigSpec) -> bool:
    return (use.get("config"), use.get("fingerprint"), use.get("against")) == (
        candidate.label,
        fingerprint(candidate),
        active.label,
    )


def check(dataset: str, specs: Sequence[ConfigSpec], *, recording: bool) -> str:
    """Whether ``dataset`` may be evaluated now: ``HoldoutError`` when not, otherwise a note to
    show ("" for none). Reads the record only when the dataset is a holdout."""
    if not dataset.startswith(PREFIX):
        if recording:
            raise HoldoutError(f"{dataset} is not a holdout; nothing to record.")
        return ""
    use = next((use for use in uses() if use.get("dataset") == dataset), None)
    if not recording:
        if use is None:
            raise HoldoutError(
                f"{dataset} is unused. Looking at it uses it up: evaluate the active and the "
                "chosen configuration on it with --record-holdout."
            )
        return f"{dataset} was used by {use.get('used_by') or use.get('config')}."
    active, candidate = specs
    if use is not None and not _is_use(use, candidate, active):
        raise HoldoutError(
            f"{dataset} was already used by {use.get('used_by') or use.get('config')}. Add the "
            "next holdout, judged before any configuration is evaluated on it."
        )
    # In the wrong order the holdout would be used up by a record no activation can match.
    if use is None and not active.label == active_config().label != candidate.label:
        raise HoldoutError(
            f"Name the active configuration ({active_config().label}) first, then another one."
        )
    return ""


def record(specs: Sequence[ConfigSpec], reports: Sequence[Report]) -> None:
    """Add the use of ``specs[1]`` against ``specs[0]`` (after ``check``); a repeated one changes
    nothing."""
    active, candidate = specs
    before, after = reports
    found = uses()
    if any(use.get("dataset") == after.dataset for use in found):
        return
    use = {
        "dataset": after.dataset,
        "config": candidate.label,
        "fingerprint": fingerprint(candidate),
        "against": active.label,
        "date": timezone.now().date().isoformat(),
        "tolerance": DEFAULT_TOLERANCE,
        "metrics": {active.label: before.metrics, candidate.label: after.metrics},
        "passed": not drops(before, after),
    }
    write_json(USES, [*found, use], what="Holdout use")


def missing_use(candidate: ConfigSpec, active: ConfigSpec) -> tuple[str, ...]:
    """Why ``candidate`` may not replace ``active``; empty with a passed holdout use."""
    mine = [use for use in uses() if _is_use(use, candidate, active)]
    if any(use.get("passed") is True for use in mine):
        return ()
    if mine:
        return (f"{mine[-1]['dataset']} not passed against {active.label}",)
    return (f"no recorded holdout use against {active.label} (evaluate_ranking --record-holdout)",)
