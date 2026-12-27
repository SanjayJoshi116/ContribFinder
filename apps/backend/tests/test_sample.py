"""The public sample page's content (change sample-page)."""

import json
from dataclasses import replace

import pytest

from services.evaluation import dataset, sample
from services.evaluation.runner import stored_config

pytestmark = pytest.mark.django_db


def test_the_committed_sample_is_current() -> None:
    committed = json.loads(sample.SAMPLE_FILE.read_text(encoding="utf-8"))
    assert committed == sample.current(), (
        "The sample page is out of date: run `npm run manage -- export_sample` and commit "
        f"{sample.SAMPLE_FILE.name}"
    )


def test_it_shows_every_label_and_no_score_or_owner() -> None:
    content = sample.current()
    labels = [match["match_label"] for match in content["matches"]]
    assert len(labels) == 5
    assert set(labels) == {"strong", "good", "partial"}
    assert all(match["reasons"] for match in content["matches"])
    assert set(content["matches"][0]) == {
        "name",
        "description",
        "match_label",
        "technologies",
        "reasons",
        "activity_label",
    }
    text = json.dumps(content)
    assert "bench/" not in text and "%" not in text


def test_a_real_developer_is_refused() -> None:
    persona = dataset.load(dataset.DEFAULT_DATASET).developers[0]
    with pytest.raises(sample.SampleError, match="real developer"):
        sample.build(replace(persona, kind=dataset.REAL), stored_config(sample.CONFIG_VERSION))
