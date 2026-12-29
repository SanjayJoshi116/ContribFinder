from collections import Counter
from dataclasses import replace
from typing import Any

from django.conf import settings

from services.profiling.collectors import (
    contribution_skills,
    dependency_skills,
    language_skills,
    topic_skills,
)
from services.profiling.confidence import compute_confidence

from .profiling_fixtures import contribution, profile, repo


def keys(evidence) -> Counter[str]:
    return Counter(e.key for e in evidence)


def test_language_evidence_per_repository() -> None:
    repos = tuple(repo(languages={"Python": 900, "Shell": 100}) for _ in range(8))
    evidence = language_skills(profile(owned=repos), 0.10)
    assert keys(evidence)["python"] == 8
    assert {e.repository_id for e in evidence if e.key == "python"} == {r.id for r in repos}
    assert all(e.source == "language" for e in evidence)
    assert evidence[0].detail == "Python · 90% of code"


def test_minor_language_ignored_primary_kept() -> None:
    r = repo(languages={"Python": 9800, "Shell": 200, "Go": 50}, primary_language="Go")
    assert set(keys(language_skills(profile(owned=(r,)), 0.10))) == {"python", "go"}


def test_own_repository_sources_read_only_owned_repositories() -> None:
    """`features.OWN_REPOSITORY_SOURCES` count as "your repositories" (MAT-2): their
    collectors must never pass a repository the developer only contributed to."""
    from services.matching.features import OWN_REPOSITORY_SOURCES

    stack: dict[str, Any] = {
        "languages": {"Python": 900},
        "topics": ("django",),
        "deps": (("pypi", "django", "requirements.txt"),),
    }
    owned = repo(**stack)
    p = profile(owned=(owned,), contributions=(contribution(prs=3, **stack),))
    collected = language_skills(p, 0.10) + topic_skills(p) + dependency_skills(p)
    assert {e.source for e in collected} == set(OWN_REPOSITORY_SOURCES)
    assert {e.repository_id for e in collected} == {owned.id}


def test_unmapped_language_ignored() -> None:
    r = repo(languages={"Makefile": 100})
    assert language_skills(profile(owned=(r,)), 0.10) == []


def test_forks_provide_no_evidence() -> None:
    fork = repo(
        languages={"Rust": 100},
        topics=("django",),
        is_fork=True,
        deps=[("cargo", "tokio", "Cargo.toml")],
    )
    p = profile(owned=(fork,))
    assert language_skills(p, 0.1) == topic_skills(p) == dependency_skills(p) == []


def test_topic_evidence() -> None:
    r = repo(topics=("django", "rest-api"))
    [evidence] = topic_skills(profile(owned=(r,)))
    assert (evidence.key, evidence.repository_id, evidence.detail) == (
        "django",
        r.id,
        '"django"',
    )


def test_dependency_evidence_one_per_skill_and_repository() -> None:
    r = repo(
        deps=[
            ("pypi", "djangorestframework", "pyproject.toml"),
            ("pypi", "celery", "pyproject.toml"),
            ("pypi", "psycopg", "pyproject.toml"),
            ("pypi", "psycopg-binary", "pyproject.toml"),
            ("pypi", "unknown-thing", "pyproject.toml"),
        ]
    )
    evidence = dependency_skills(profile(owned=(r,)))
    assert keys(evidence) == {"django-rest-framework": 1, "celery": 1, "postgresql": 1}
    drf = next(e for e in evidence if e.key == "django-rest-framework")
    assert drf.detail == "pyproject.toml: djangorestframework"


def test_merged_pull_request_evidence() -> None:
    c = contribution(prs=1, full_name="pallets/flask", languages={"Python": 100})
    [evidence] = contribution_skills(profile(contributions=(c,)), 0.1, 3)
    assert (evidence.key, evidence.source, evidence.repository_id) == (
        "python",
        "pull_request",
        c.repo.id,
    )
    assert evidence.detail == "1 merged pull request"


def test_repeated_contribution() -> None:
    c = contribution(prs=4, languages={"Go": 100})
    evidence = contribution_skills(profile(contributions=(c,)), 0.1, 3)
    assert Counter(e.source for e in evidence) == {"pull_request": 1, "repeated_contribution": 1}


def test_pushes_are_commit_evidence_and_topics_only_topics() -> None:
    c = contribution(pushes=2, languages={"TypeScript": 100}, topics=("react",))
    evidence = contribution_skills(profile(contributions=(c,)), 0.1, 3)
    assert {(e.key, e.source) for e in evidence} == {
        ("typescript", "commit"),
        ("react", "contributed_topic"),
    }
    assert evidence[0].detail.startswith("2 pushes")


def test_topic_of_a_contributed_project_is_one_weak_record() -> None:
    c = contribution(prs=5, pushes=2, languages={"Python": 100}, topics=("fastapi",))
    evidence = contribution_skills(profile(contributions=(c,)), 0.1, 3)
    [fastapi] = [e for e in evidence if e.key == "fastapi"]
    assert (fastapi.source, fastapi.repository_id, fastapi.detail, fastapi.observed_at) == (
        "contributed_topic",
        c.repo.id,
        '"fastapi"',
        c.observed_at,
    )
    confidence = compute_confidence(
        [fastapi],
        settings.EVIDENCE_WEIGHTS,
        decay=settings.EVIDENCE_REPEAT_DECAY,
        cap=settings.CONFIDENCE_CAP,
    )
    assert confidence == 0.30


def test_topic_naming_a_language_is_no_contribution_evidence() -> None:
    c = contribution(prs=5, languages={"Python": 99, "SQL": 1}, topics=("sql", "python"))
    evidence = contribution_skills(profile(contributions=(c,)), 0.1, 3)
    assert {(e.key, e.source) for e in evidence} == {
        ("python", "pull_request"),
        ("python", "repeated_contribution"),
    }


def test_link_without_contributions_left_gives_no_topic_evidence() -> None:
    c = contribution(topics=("react",), languages={"TypeScript": 100})
    assert contribution_skills(profile(contributions=(c,)), 0.1, 3) == []


def found(**kw: Any) -> dict[tuple[str, str], str]:
    evidence = contribution_skills(profile(contributions=(contribution(**kw),)), 0.1, 3)
    return {(e.key, e.source): e.detail for e in evidence}


def test_documentation_fix_is_no_language_evidence() -> None:
    assert found(prs=1, files=(("md",),), languages={"Rust": 100}) == {}


def test_only_pull_requests_that_touch_the_language_count() -> None:
    files = (("go", "md"), ("md",), ("go",), ("yml",))
    assert found(prs=4, files=files, languages={"Go": 100}) == {
        ("go", "pull_request"): "2 merged pull requests that changed Go files"
    }


def test_repeated_contribution_of_known_files() -> None:
    evidence = found(prs=3, files=(("go",),) * 3, languages={"Go": 100})
    assert evidence["go", "repeated_contribution"] == (
        "3 merged pull requests to the same repository that changed Go files"
    )


def test_unread_pull_requests_count_for_every_language() -> None:
    evidence = found(prs=4, files=(("md",),), languages={"Go": 50, "Rust": 50})
    for slug in ("go", "rust"):
        assert evidence[slug, "pull_request"] == "3 merged pull requests"
        assert (slug, "repeated_contribution") in evidence


def test_a_shared_kind_of_file_counts_for_each_language() -> None:
    evidence = found(prs=1, files=(("h",),), languages={"C": 50, "C++": 50})
    assert set(evidence) == {("c", "pull_request"), ("cpp", "pull_request")}


def test_pushes_count_whatever_the_pull_requests_touched() -> None:
    evidence = found(prs=1, pushes=2, files=(("md",),), languages={"Go": 100})
    assert evidence == {("go", "commit"): "2 pushes"}


def test_no_contributions() -> None:
    assert contribution_skills(profile(), 0.1, 3) == []


def test_an_incomplete_file_list_counts_even_when_the_stored_count_is_too_low() -> None:
    go = contribution(prs=2, files=(("md",), ("md",)), languages={"Go": 100})
    known = contribution_skills(profile(contributions=(go,)), 0.1, 3)
    assert known == []
    more = replace(go, unknown_files=1)
    [evidence] = contribution_skills(profile(contributions=(more,)), 0.1, 3)
    assert (evidence.key, evidence.detail) == ("go", "1 merged pull request")
