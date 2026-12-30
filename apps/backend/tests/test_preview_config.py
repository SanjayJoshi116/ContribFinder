"""Preview of a scoring configuration on one user's stored list (spec:
recommendation-evaluation; change preview-config-on-stored-list)."""

import json
from io import StringIO
from pathlib import Path
from typing import Any

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.forms.models import model_to_dict

from feedback.models import DismissedRepository
from jobs.models import SyncJob
from recommendations.models import Recommendation, ScoringConfig
from services.evaluation.preview import compare_lists
from services.ranking.config import V2_PARAMS, V2_WEIGHTS
from services.ranking.score import Scored

from .test_matching_signals import repo
from .test_recommendation_generation import (  # noqa: F401 - pytest fixtures
    developer,
    generate,
    pool,
)


def scored(pk: int, label: str = "good", **parts: float) -> Scored:
    data = repo(id=pk, full_name=f"org/repo-{pk}")
    return Scored(data, {}, {}, sum(parts.values()), label, parts=parts or {"skill": 0.4})


def test_equal_lists() -> None:
    ranked = [scored(1), scored(2, "partial")]
    result = compare_lists(ranked, ranked, 50)
    assert result.equal
    assert result.labels_before == result.labels_after == {"good": 1, "partial": 1}
    assert compare_lists([], [], 50).equal


def test_entering_and_leaving_at_the_cut() -> None:
    before = [scored(1), scored(2, skill=0.3, framework=0.0), scored(3, skill=0.3)]
    after = [scored(1), scored(3, skill=0.3, framework=0.08), scored(2, skill=0.3, framework=0.0)]
    result = compare_lists(before, after, 2)
    [entering], [leaving] = result.entering, result.leaving
    assert (entering.name, entering.before, entering.after) == ("org/repo-3", None, 2)
    assert entering.why == "largest change: framework +0.08"
    assert (leaving.name, leaving.before, leaving.after) == ("org/repo-2", 2, None)
    assert leaving.why == "moved by other projects"
    assert not result.equal and not result.moved


def test_project_only_one_configuration_ranks() -> None:
    result = compare_lists([scored(1)], [], 50)
    assert result.leaving[0].why == "ranked by one configuration only"
    assert compare_lists([], [scored(1)], 50).entering[0].label_before == ""


def test_moves_and_labels() -> None:
    others = [scored(pk) for pk in range(2, 8)]
    result = compare_lists([scored(1), *others], [*others, scored(1, "partial")], 50)
    [moved] = result.moved
    assert (moved.name, moved.before, moved.after) == ("org/repo-1", 1, 7)
    assert moved.why == "moved by other projects"
    assert result.relabeled == [moved]
    assert result.smaller_moves == 6  # the others, one place each


# --- The command ------------------------------------------------------------------------------


def run(user_id: int, **options: Any) -> str:
    out = StringIO()
    call_command("preview_config", user_id=user_id, stdout=out, **options)
    return out.getvalue()


@pytest.mark.django_db
def test_active_configuration_gives_the_generated_list(
    user,
    developer,
    pool,
    monkeypatch,
) -> None:
    generate(user)
    seen = []

    def record(before, after, cut):
        seen.append([(s.repo.id, s.label) for s in after[:cut]])
        return compare_lists(before, after, cut)

    monkeypatch.setattr("services.evaluation.preview.compare_lists", record)
    assert "The lists are equal." in run(user.pk, config="v2-deterministic")
    stored = Recommendation.objects.order_by("rank").values_list("repository_id", "match_label")
    assert seen == [list(stored)] and seen[0]


@pytest.mark.django_db
def test_configuration_file_changes_nothing_stored(
    user,
    developer,
    pool,
    tmp_path: Path,
) -> None:
    generate(user)
    DismissedRepository.objects.create(user=user, repository=pool["plain"])
    config, out = tmp_path / "config.json", tmp_path / "out.json"
    params = {**V2_PARAMS, "bands": {"strong": 0.99, "good": 0.98}}
    config.write_text(json.dumps({"weights": V2_WEIGHTS, "params": params}), encoding="utf-8")

    def rows() -> list[dict[str, Any]]:
        return [model_to_dict(r) for r in Recommendation.objects.order_by("pk")]

    before, configs = rows(), ScoringConfig.objects.count()
    text = run(user.pk, config_file=str(config), json=str(out))
    assert rows() == before and ScoringConfig.objects.count() == configs

    assert "encode/django-tool  strong -> partial" in text
    assert "someone/pylib" not in text  # dismissed since
    assert "Only evaluate_ranking decides" in text
    written = json.loads(out.read_text(encoding="utf-8"))
    assert written["before"] == "v2-deterministic" and not written["equal"]
    assert "encode/django-tool" in {c["name"] for c in written["relabeled"]}


@pytest.mark.django_db
def test_no_candidates_and_an_active_job(user, developer) -> None:
    text = run(user.pk, config="v1-deterministic", against="v2-deterministic")
    assert "0 projects" in text and "The lists are equal." in text
    assert "job of this user is active" not in text
    SyncJob.objects.create(user=user, job_type="recommendation_generation", status="PENDING")
    assert "job of this user is active" in run(user.pk, config="v1-deterministic")


@pytest.mark.django_db
def test_refusals(user, tmp_path: Path) -> None:
    broken = tmp_path / "broken.json"
    broken.write_text("{}", encoding="utf-8")
    with pytest.raises(CommandError, match="Unknown scoring configuration"):
        run(user.pk, config="v99")
    with pytest.raises(CommandError, match="is invalid"):
        run(user.pk, config_file=str(broken))
    with pytest.raises(CommandError, match="No analyzed profile"):
        run(user.pk, config="v1-deterministic")
