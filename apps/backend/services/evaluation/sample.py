"""The public sample page's content: an invented benchmark persona and some of its matches, ranked
and explained by the stages real recommendations use (spec: sample-page). The frontend commits
the file; ``tests/test_sample.py`` fails when it is out of date."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from django.conf import settings

from services.ranking import explain
from services.ranking.pipeline import rank_pool
from services.ranking.score import GOOD, PARTIAL, Scored
from services.ranking.service import technologies_json

from . import dataset as datasets
from .baseline import MIN_SCORE, TOP_N
from .dataset import BenchmarkDeveloper
from .runner import ConfigSpec, issues_from, stored_config

SAMPLE_FILE = Path(settings.REPO_ROOT) / "apps/frontend/src/features/sample/sample.json"
PERSONA_ID = "dev-django"
# Named, not the active one: activating a configuration must not break the test. Rewrite the
# sample after an activation.
CONFIG_VERSION = "v2-deterministic"
BEST = 3


class SampleError(Exception):
    pass


def current() -> dict[str, Any]:
    """What the committed file must hold."""
    developers = datasets.load(datasets.DEFAULT_DATASET).developers
    persona = next(dev for dev in developers if dev.id == PERSONA_ID)
    return build(persona, stored_config(CONFIG_VERSION))


def build(dev: BenchmarkDeveloper, spec: ConfigSpec) -> dict[str, Any]:
    if dev.kind != datasets.PERSONA:
        raise SampleError(f"{dev.id} is a real developer; the sample shows invented ones only")
    ranked = rank_pool(
        dev.features,
        dev.candidates,
        spec.weights,
        spec.params,
        issues_from(dev.issues),
        min_score=MIN_SCORE,
        top_n=TOP_N,
    )
    skills = sorted(dev.features.skills.values(), key=lambda s: (-s.confidence, s.name))
    return {
        "developer": {"description": dev.description, "skills": [s.name for s in skills]},
        "matches": [_match(scored, dev) for scored in _selection(ranked)],
    }


def _selection(ranked: list[Scored]) -> list[Scored]:
    """The best matches, then the best good and the best partial one after them."""
    chosen = ranked[:BEST]
    for label in (GOOD, PARTIAL):
        found = next((s for s in ranked[BEST:] if s.label == label), None)
        if found is None:
            raise SampleError(f"The persona has no {label} match to show")
        chosen.append(found)
    return chosen


def _match(scored: Scored, dev: BenchmarkDeveloper) -> dict[str, Any]:
    snapshot = scored.repo.snapshot
    return {
        # Without the owner: the benchmark's may be a real account on GitHub.
        "name": scored.repo.full_name.split("/")[1],
        "description": scored.repo.description,
        "match_label": scored.label,
        "technologies": technologies_json(dict(scored.techs), dev.features),
        "reasons": [
            {"type": reason.type, "text": reason.text}
            for reason in explain.reasons(scored.signals, scored.parts)
        ],
        "activity_label": snapshot.activity_label if snapshot else "",
    }
