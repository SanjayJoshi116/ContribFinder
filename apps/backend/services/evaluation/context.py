"""What helps to read an evaluation (spec: recommendation-evaluation "Simple orders in the
evaluation report", "Effect of each signal on a dataset"; change evaluation-report-context).
Information only: no verdict, baseline or activation reads it."""

from __future__ import annotations

import random
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from services.matching.technologies import repository_technologies

from . import metrics
from .dataset import PERSONA, BenchmarkDeveloper, Dataset
from .runner import ConfigSpec, Report

RANDOM_ORDER = "random order"
SEARCH_RANK = "search rank"
SHARED = "shared technologies"
RANDOM_ORDERS = 200
SEED = 20261231


def simple_orders(dataset: Dataset, tech_sources: Mapping[str, Any]) -> dict[str, dict[str, float]]:
    """The metrics of three orders of each developer's whole pool, without the relevance gate and
    the minimum score: they show how far no knowledge gets."""

    def mean(order: Callable[[BenchmarkDeveloper], list[str]], times: int = 1) -> dict[str, float]:
        return metrics.mean(
            [
                metrics.developer_metrics(order(dev), dev.judgments)
                for _ in range(times)
                for dev in dataset.developers
            ]
        )

    rng = random.Random(SEED)  # noqa: S311 - reproducible statistics, not security

    def shuffled(dev: BenchmarkDeveloper) -> list[str]:
        return rng.sample([repo.full_name for repo in dev.candidates], len(dev.candidates))

    def by_search_rank(dev: BenchmarkDeveloper) -> list[str]:
        ranked = sorted(
            dev.candidates,
            key=lambda r: (r.best_search_rank is None, r.best_search_rank or 0, r.full_name),
        )
        return [repo.full_name for repo in ranked]

    def by_shared(dev: BenchmarkDeveloper) -> list[str]:
        shared = {
            repo.full_name: sum(
                dev.features.confidence(slug) > 0
                for slug in repository_technologies(
                    repo.languages, repo.topics, repo.dependencies, tech_sources
                )
            )
            for repo in dev.candidates
        }
        return sorted(shared, key=lambda name: (-shared[name], name))

    found = {RANDOM_ORDER: mean(shuffled, RANDOM_ORDERS)}
    if any(r.best_search_rank is not None for dev in dataset.developers for r in dev.candidates):
        found[SEARCH_RANK] = mean(by_search_rank)
    return {**found, SHARED: mean(by_shared)}


def has_personas(dataset: Dataset) -> bool:
    return any(dev.kind == PERSONA for dev in dataset.developers)


@dataclass(frozen=True)
class Effect:
    signal: str
    differences: dict[str, float]  # metric -> without the signal minus with it
    developers: int  # for whom any metric changes


def signal_effects(
    spec: ConfigSpec, report: Report, evaluate: Callable[[ConfigSpec], Report]
) -> Sequence[Effect]:
    """``spec`` without one signal after the other, the other weights as they are, compared with
    its ``report``. ``evaluate`` is the evaluation that gave the report."""
    effects = []
    for signal in spec.weights:
        without = evaluate(replace(spec, weights={**spec.weights, signal: 0.0}))
        effects.append(
            Effect(
                signal,
                {
                    name: round(without.metrics[name] - report.metrics[name], metrics.PLACES)
                    for name in metrics.METRICS
                },
                sum(
                    a.metrics != b.metrics
                    for a, b in zip(report.developers, without.developers, strict=True)
                ),
            )
        )
    return effects
