"""Paired bootstrap over developers (spec: recommendation-evaluation "Uncertainty of a
comparison"; change evaluation-confidence, design D1). Pure.

Each resample draws as many developers as there are, with replacement, and takes the mean of
the candidate's minus the baseline's value for the drawn developers. The interval is the 2.5th
and 97.5th percentile of the resampled means (nearest rank, rounded outwards). Information only:
it never changes the improvement verdict. A difference is marked only with at least
``MIN_MARKED_DEVELOPERS`` developers (change services-evaluation-review-fixes, design D1).

``independent`` does the same for the grades of two groups that are not pairs (change
blind-sheets-that-decide, design D1).
"""

from __future__ import annotations

import math
import random
from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from .metrics import PLACES

DEFAULT_RESAMPLES = 10_000
DEFAULT_SEED = 20261024
LOW, HIGH = 0.025, 0.975
# The fewest developers for which an exact two-sided sign test can reach 5%: n of n agreeing
# gives p = 2 * 0.5**n, 0.0625 at 5 and 0.031 at 6.
MIN_MARKED_DEVELOPERS = 6
MIN_GRADES = 10  # per group; with fewer the answer is always "cannot tell"


@dataclass(frozen=True)
class Interval:
    diff: float  # observed mean difference, candidate minus baseline
    low: float
    high: float
    not_better: float  # share of resamples whose difference is 0 or below
    developers: int

    @property
    def too_few(self) -> bool:
        """Too few developers for any difference to be marked."""
        return self.developers < MIN_MARKED_DEVELOPERS

    @property
    def marked(self) -> bool:
        """Enough developers, and the interval lies entirely above or entirely below 0."""
        return not self.too_few and (self.low > 0 or self.high < 0)

    def as_dict(self) -> dict[str, Any]:
        return {
            "diff": round(self.diff, PLACES),
            "low": round(self.low, PLACES),
            "high": round(self.high, PLACES),
            "not_better": round(self.not_better, PLACES),
            "marked": self.marked,
            "developers": self.developers,
            "too_few": self.too_few,
        }


@dataclass(frozen=True)
class Difference:
    diff: float  # mean of the new group minus mean of the old one
    low: float
    high: float
    grades: int  # in the smaller group

    @property
    def answer(self) -> str:
        if self.grades >= MIN_GRADES:
            if self.low > 0:
                return "better"
            if self.high < 0:
                return "worse"
        return "cannot tell"


def draws(
    n: int, *, resamples: int = DEFAULT_RESAMPLES, seed: int = DEFAULT_SEED
) -> list[list[int]]:
    """The developer indexes of each resample. One generator per call, so the draws depend
    only on the developer count, the resample count and the seed."""
    if n < 1:
        raise ValueError("a comparison needs at least one developer")
    if resamples < 1:
        raise ValueError("resamples must be at least 1")
    rng = random.Random(seed)  # noqa: S311 - reproducible statistics, not security
    return [rng.choices(range(n), k=n) for _ in range(resamples)]


def paired(
    baseline: Sequence[float],
    candidate: Sequence[float],
    *,
    resamples: int = DEFAULT_RESAMPLES,
    seed: int = DEFAULT_SEED,
    drawn: Sequence[Sequence[int]] | None = None,
) -> Interval:
    """``drawn`` reuses one ``draws(len(baseline), ...)`` across the metrics of a comparison;
    without it the call draws its own, so an interval depends only on its own inputs."""
    if len(baseline) != len(candidate):
        raise ValueError("baseline and candidate must list the same developers")
    diffs = [c - b for b, c in zip(baseline, candidate, strict=True)]
    n = len(diffs)
    if drawn is None:
        drawn = draws(n, resamples=resamples, seed=seed)
    means = sorted(sum(diffs[i] for i in indexes) / n for indexes in drawn)
    low, high = _interval(means)
    return Interval(
        diff=sum(diffs) / n,
        low=low,
        high=high,
        not_better=bisect_right(means, 0) / len(means),
        developers=n,
    )


def _interval(ordered: Sequence[float]) -> tuple[float, float]:
    last = len(ordered) - 1
    return ordered[math.floor(LOW * last)], ordered[math.ceil(HIGH * last)]


def independent(old: Sequence[float], new: Sequence[float]) -> Difference:
    """Each group is drawn again from its own values; both need at least one."""
    rng = random.Random(DEFAULT_SEED)  # noqa: S311 - reproducible statistics, not security

    def mean(values: Sequence[float]) -> float:
        return sum(values) / len(values)

    low, high = _interval(
        sorted(
            mean(rng.choices(new, k=len(new))) - mean(rng.choices(old, k=len(old)))
            for _ in range(DEFAULT_RESAMPLES)
        )
    )
    return Difference(mean(new) - mean(old), low, high, min(len(old), len(new)))
