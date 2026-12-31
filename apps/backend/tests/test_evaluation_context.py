"""Report context and learning goals (changes evaluation-report-context, longer-benchmark-pools)."""

import json
from functools import partial
from io import StringIO
from typing import Any

import pytest
from django.core.management import CommandError, call_command

from services.evaluation import baseline
from services.evaluation.context import (
    RANDOM_ORDER,
    SEARCH_RANK,
    SHARED,
    signal_effects,
    simple_orders,
)
from services.evaluation.dataset import DEFAULT_DATASET, load, parse
from services.evaluation.runner import evaluate, stored_config
from services.ranking.config import V2_PARAMS

from .test_evaluation_dataset import errors_of, minimal

SOURCES = V2_PARAMS["tech_sources"]
V2 = "v2-deterministic"


def with_goals(*goals: Any) -> dict[str, Any]:
    raw = minimal()
    raw["developers"][0]["goals"] = list(goals)
    return raw


def test_simple_orders() -> None:
    dataset = parse(minimal())
    orders = simple_orders(dataset, SOURCES)
    assert list(orders) == [RANDOM_ORDER, SEARCH_RANK, SHARED]
    # Two projects, one relevant: first in every informed order, in about half of the random ones.
    assert orders[SEARCH_RANK]["mrr"] == orders[SHARED]["mrr"] == 1.0
    assert 0.6 < orders[RANDOM_ORDER]["mrr"] < 0.9
    assert orders == simple_orders(dataset, SOURCES)


def test_no_search_rank_no_order_by_it() -> None:
    raw = minimal()
    for candidate in raw["developers"][0]["candidates"]:
        candidate["best_search_rank"] = None
    assert SEARCH_RANK not in simple_orders(parse(raw), SOURCES)


@pytest.mark.django_db
def test_signal_effects() -> None:
    dataset = load(DEFAULT_DATASET)
    run = partial(evaluate, dataset, min_score=baseline.MIN_SCORE, top_n=baseline.TOP_N)
    spec = stored_config(V2)
    effects = {e.signal: e for e in signal_effects(spec, run(spec), run)}
    assert set(effects) == set(spec.weights)
    assert effects["skill"].developers >= 1

    small = partial(evaluate, parse(minimal()), min_score=0.0, top_n=50)
    silent = signal_effects(spec, small(spec), small)
    assert all(e.developers == 0 and set(e.differences.values()) == {0.0} for e in silent)


@pytest.mark.django_db
def test_report_shows_context_and_records_none_of_it(tmp_path) -> None:
    path, report = tmp_path / "mini.json", tmp_path / "out.json"
    path.write_text(json.dumps(minimal()), encoding="utf-8")
    out = StringIO()
    call_command("evaluate_ranking", dataset=str(path), signals=True, json=str(report), stdout=out)
    text = out.getvalue()
    assert RANDOM_ORDER in text and "was invented with their grades" in text
    assert "without one signal" in text
    body = json.loads(report.read_text(encoding="utf-8"))
    assert [r["config"] for r in body["reports"]] == [V2]
    assert set(body["simple_orders"][0]["orders"]) == {RANDOM_ORDER, SEARCH_RANK, SHARED}
    assert body["signal_effects"][0]["config"] == V2


def test_unknown_goal() -> None:
    assert any("unknown goal 'cobolx'" in error for error in errors_of(with_goals("cobolx")))
    assert any("goals must be a list" in error for error in errors_of(with_goals(7)))


@pytest.mark.django_db
def test_a_goal_lets_its_project_in() -> None:
    run = partial(evaluate, spec=stored_config(V2), min_score=0.0, top_n=50)
    assert [name for name, _ in run(parse(minimal())).developers[0].top] == ["bench/django-kit"]
    report = run(parse(with_goals("go")))
    assert {name for name, _ in report.developers[0].top} == {"bench/django-kit", "bench/go-proxy"}
    assert report.goal_confidence == 0.40
    # Without strength the goal is none.
    assert len(run(parse(with_goals("go")), goal_confidence=0.0).developers[0].top) == 1


@pytest.mark.django_db
def test_goal_strength_of_a_run(tmp_path, settings) -> None:
    settings.LEARNING_GOAL_CONFIDENCE = 0.9  # never read by an evaluation
    path = tmp_path / "mini.json"
    path.write_text(json.dumps(with_goals("go")), encoding="utf-8")

    def output(**options: Any) -> str:
        out = StringIO()
        call_command("evaluate_ranking", dataset=str(path), stdout=out, **options)
        return out.getvalue()

    assert "a learning goal counts for 0.40" in output()
    assert "a learning goal counts for 0.20" in output(goal_confidence=0.2)
    with pytest.raises(CommandError, match="between 0 and 1"):
        output(goal_confidence=1.5)
    with pytest.raises(CommandError, match="pinned strength"):
        output(goal_confidence=0.2, write_baseline=True)
