"""Record of holdout uses (change holdout-record)."""

import json
from io import StringIO
from pathlib import Path
from typing import Any

import pytest
from django.core.management import CommandError, call_command

from recommendations.models import ScoringConfig
from services.evaluation import baseline, holdouts
from services.evaluation.runner import ConfigSpec, Verdict, stored_config
from services.ranking import activation
from services.ranking.activation import ActivationRefused, activate
from services.ranking.config import V1_PARAMS, V1_WEIGHTS

from .shared_fixtures import active_configs
from .test_evaluation_dataset import minimal

pytestmark = pytest.mark.django_db

V1, V2 = "v1-deterministic", "v2-deterministic"


@pytest.fixture
def folder(tmp_path: Path, monkeypatch) -> Path:
    """An evaluation folder with the unused holdout-v4 and the used holdout-v1."""
    for name in ("holdout-v1", "holdout-v4"):
        text = json.dumps(minimal() | {"name": name})
        (tmp_path / f"{name}.json").write_text(text, encoding="utf-8")
    uses = tmp_path / "holdout-uses.json"
    uses.write_text(
        json.dumps([{"dataset": "holdout-v1", "used_by": "change old"}]), encoding="utf-8"
    )
    monkeypatch.setattr(holdouts, "USES", uses)
    monkeypatch.setattr(baseline, "BASELINES", tmp_path / "baselines.json")
    return tmp_path


def run(folder: Path, holdout: str, *args: str) -> str:
    out = StringIO()
    path = str(folder / f"{holdout}.json")
    call_command("evaluate_ranking", "--dataset", path, *args, stdout=out)
    return out.getvalue()


def pair(candidate: str = V1, active: str = V2) -> tuple[str, ...]:
    return ("--config", active, "--config", candidate, "--record-holdout")


def test_the_committed_record_names_every_holdout_so_far() -> None:
    assert {use["dataset"] for use in holdouts.uses()} >= {
        "holdout-v1",
        "holdout-v2",
        "holdout-v3",
    }


def test_first_use_is_recorded_and_can_be_repeated(folder: Path) -> None:
    output = run(folder, "holdout-v4", *pair())
    use = holdouts.uses()[-1]
    assert (use["dataset"], use["config"], use["against"]) == ("holdout-v4", V1, V2)
    assert set(use["metrics"]) == {V1, V2} and use["passed"] is True
    assert "ndcg@10" in output and "passed" in output

    before = holdouts.USES.read_bytes()
    run(folder, "holdout-v4", *pair())
    assert holdouts.USES.read_bytes() == before


def test_a_second_configuration_is_refused(folder: Path) -> None:
    run(folder, "holdout-v4", *pair())
    ScoringConfig.objects.create(version="v3-other", weights=V1_WEIGHTS, params=V1_PARAMS)
    with pytest.raises(CommandError, match=f"already used by {V1}"):
        run(folder, "holdout-v4", *pair("v3-other"))


@pytest.mark.parametrize("args", [pair(V2, V1), pair(V2, V2), pair(V1, V1)])
def test_the_active_configuration_comes_first(folder: Path, args) -> None:
    with pytest.raises(CommandError, match="active configuration"):
        run(folder, "holdout-v4", *args)
    assert len(holdouts.uses()) == 1


def test_a_recorded_use_can_be_repeated_after_activation(folder: Path) -> None:
    run(folder, "holdout-v4", *pair())
    ScoringConfig.objects.filter(version=V2).update(is_active=False)
    ScoringConfig.objects.filter(version=V1).update(is_active=True)
    assert "ndcg@10" in run(folder, "holdout-v4", *pair())
    assert len(holdouts.uses()) == 2


def test_an_unused_holdout_is_not_shown_without_recording(folder: Path) -> None:
    out = StringIO()
    with pytest.raises(CommandError, match="unused"):
        call_command("evaluate_ranking", "--dataset", str(folder / "holdout-v4.json"), stdout=out)
    assert out.getvalue() == ""
    assert len(holdouts.uses()) == 1


def test_a_used_holdout_says_what_used_it(folder: Path) -> None:
    output = run(folder, "holdout-v1")
    assert "holdout-v1 was used by change old" in output and "ndcg@10" in output


@pytest.mark.parametrize(
    "args",
    [
        ("--config", V1, "--record-holdout"),
        (*pair(), "--top-n", "5"),
        (*pair(), "--min-score", "0.2"),
        (*pair(), "--write-baseline"),
    ],
)
def test_recording_takes_two_stored_configurations_only(folder: Path, args) -> None:
    with pytest.raises(CommandError, match="exactly two --config"):
        run(folder, "holdout-v4", *args)
    assert len(holdouts.uses()) == 1


def use_of(candidate: ConfigSpec, against: str, passed: bool) -> dict[str, Any]:
    return {
        "dataset": "holdout-v4",
        "config": candidate.label,
        "fingerprint": holdouts.fingerprint(candidate),
        "against": against,
        "passed": passed,
    }


@pytest.fixture
def improves(monkeypatch) -> None:
    """The benchmark is won, so only the holdout decides."""
    monkeypatch.setattr(activation, "evaluate", lambda dataset, spec, **kwargs: spec)
    monkeypatch.setattr(activation, "compare", lambda base, others: [Verdict("x", True, ())])


@pytest.mark.parametrize(
    ("against", "passed", "message"),
    [(None, True, "no recorded holdout use"), (V2, False, "not passed"), ("v0", True, "no recor")],
    ids=["missing", "failed", "other active"],
)
def test_activation_needs_a_passed_use(folder, improves, against, passed, message) -> None:
    if against:
        holdouts.USES.write_text(
            json.dumps([use_of(stored_config(V1), against, passed)]), encoding="utf-8"
        )
    with pytest.raises(ActivationRefused) as refused:
        activate(V1)
    assert any(message in failure for failure in refused.value.failures)
    assert active_configs() == [V2]

    assert activate(V1, force=True, reason="rollback").forced is True
    assert active_configs() == [V1]


def test_activation_with_a_passed_use(folder, improves) -> None:
    holdouts.USES.write_text(json.dumps([use_of(stored_config(V1), V2, True)]), encoding="utf-8")
    assert activate(V1).forced is False
    assert active_configs() == [V1]


def test_a_use_of_other_weights_does_not_count(folder, improves) -> None:
    spec = stored_config(V1)
    other = ConfigSpec(spec.label, {**spec.weights, "skill": 0.0}, spec.params)
    holdouts.USES.write_text(json.dumps([use_of(other, V2, True)]), encoding="utf-8")
    with pytest.raises(ActivationRefused):
        activate(V1)
