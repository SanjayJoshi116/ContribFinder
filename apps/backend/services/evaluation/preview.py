"""What another scoring configuration would change in one user's recommendations (spec:
recommendation-evaluation "Preview of a configuration on a stored list"). Information only: the
improvement rule decides on the benchmark, never on one list."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

from developers.models import DeveloperProfile
from recommendations.models import ScoringConfig
from services.matching.features import load_candidates, load_developer
from services.ranking.score import Scored
from services.ranking.service import rank_stored

from .runner import ConfigSpec

MIN_MOVE = 5  # places; smaller moves are only counted


@dataclass(frozen=True)
class Change:
    """One project in two lists. A place is None outside the list, and the label is empty where
    the configuration did not rank the project at all."""

    name: str
    before: int | None
    after: int | None
    label_before: str
    label_after: str
    signal: str | None  # whose contribution differs most; None when it is unknown or none does
    difference: float

    @property
    def why(self) -> str:
        if not self.label_before or not self.label_after:
            return "ranked by one configuration only"
        if self.signal is None:
            return "moved by other projects"
        return f"largest change: {self.signal} {self.difference:+.2f}"


@dataclass(frozen=True)
class Preview:
    labels_before: dict[str, int]
    labels_after: dict[str, int]
    entering: list[Change]
    leaving: list[Change]
    relabeled: list[Change]  # in both lists
    moved: list[Change]  # in both lists, by MIN_MOVE places or more
    smaller_moves: int

    @property
    def equal(self) -> bool:
        changes = (self.entering, self.leaving, self.relabeled, self.moved)
        return not any(changes) and not self.smaller_moves

    def as_dict(self) -> dict[str, Any]:
        return {**asdict(self), "equal": self.equal}


def compare_lists(before: Sequence[Scored], after: Sequence[Scored], top_n: int) -> Preview:
    """Compare two complete rankings of the same projects, each cut to ``top_n``."""
    old = {s.repo.id: (place, s) for place, s in enumerate(before, start=1)}
    new = {s.repo.id: (place, s) for place, s in enumerate(after, start=1)}
    entering, leaving, relabeled, moved = [], [], [], []
    smaller = 0
    # By new place, then those only the old configuration ranked.
    names = {s.repo.id: s.repo.full_name for s in (*after, *before)}
    for pk, name in names.items():
        change = _change(name, old.get(pk), new.get(pk), top_n)
        if change.before is None and change.after is None:
            continue
        if change.before is None:
            entering.append(change)
        elif change.after is None:
            leaving.append(change)
        else:
            if change.label_before != change.label_after:
                relabeled.append(change)
            places = abs(change.before - change.after)
            if places >= MIN_MOVE:
                moved.append(change)
            elif places:
                smaller += 1
    leaving.sort(key=lambda change: change.before or 0)
    return Preview(
        labels_before=dict(Counter(s.label for s in before[:top_n])),
        labels_after=dict(Counter(s.label for s in after[:top_n])),
        entering=entering,
        leaving=leaving,
        relabeled=relabeled,
        moved=moved,
        smaller_moves=smaller,
    )


def _change(
    name: str, old: tuple[int, Scored] | None, new: tuple[int, Scored] | None, top_n: int
) -> Change:
    signal, difference = None, 0.0
    if old and new:
        parts_old, parts_new = old[1].parts, new[1].parts
        differences = {
            # Rounded as scores are, so noise in the last digits is no change.
            part: round(parts_new.get(part, 0.0) - parts_old.get(part, 0.0), 4)
            for part in sorted({*parts_old, *parts_new})
        }
        largest = max(differences, key=lambda part: abs(differences[part]), default=None)
        if largest is not None and differences[largest]:
            signal, difference = largest, differences[largest]
    return Change(
        name=name,
        before=old[0] if old and old[0] <= top_n else None,
        after=new[0] if new and new[0] <= top_n else None,
        label_before=old[1].label if old else "",
        label_after=new[1].label if new else "",
        signal=signal,
        difference=difference,
    )


def preview(
    profile: DeveloperProfile, before: ConfigSpec, after: ConfigSpec, top_n: int, now: datetime
) -> Preview:
    """The lists a generation would store now with each configuration, compared."""
    dev = load_developer(profile)
    candidates = load_candidates(profile, now=now)

    def ranked(spec: ConfigSpec) -> list[Scored]:
        config = ScoringConfig(
            version=spec.label, weights=dict(spec.weights), params=dict(spec.params)
        )  # never saved
        return rank_stored(dev, candidates, config, now)

    return compare_lists(ranked(before), ranked(after), top_n)
