from dataclasses import replace
from datetime import UTC, datetime

import pytest

from services.discovery.queries import (
    DiscoveryInput,
    InterestSignal,
    QueryConfig,
    SkillSignal,
    allocate,
    band_label,
    lower_ceiling,
    plan_queries,
)

NOW = datetime(2026, 9, 29, 12, tzinfo=UTC)
QUALIFIERS = "archived:false fork:false is:public pushed:>=2026-04-02 stars:>=20 -user:octocat"
CFG = QueryConfig(
    max_queries=10,
    shares={"language": 2, "skill": 4, "interest": 3, "topic": 1},
    bands=((20, None),),
    max_push_age_days=180,
    min_skill_confidence=0.3,
)


def skill(slug: str, confidence: float = 0.8, *sources: str) -> SkillSignal:
    return SkillSignal(slug, confidence, frozenset(sources or ("language", "dependency")))


def data(skills=(), interests=(), topics=()) -> DiscoveryInput:
    return DiscoveryInput(
        login="octocat",
        skills=tuple(skills),
        interests=tuple(InterestSignal(slug, strength) for slug, strength in interests),
        own_repository_topics=tuple(tuple(t) for t in topics),
        now=NOW,
    )


def cores(plan) -> list[tuple[str, str]]:
    return [(q.source, q.core) for q in plan]


def test_python_django_developer_tooling_example() -> None:
    plan = plan_queries(
        data([skill("python", 0.9), skill("django", 0.7)], [("developer-tooling", 0.6)]), CFG
    )
    assert cores(plan) == [
        ("language_search", "language:Python"),
        ("skill_search", "topic:django language:Python"),
        ("interest_search", "topic:developer-tools language:Python"),
        ("interest_search", "topic:developer-tools"),
    ]
    lowered = QUALIFIERS.replace("stars:>=20", "stars:20..200")
    assert [q.q for q in plan] == [
        f"{q.core} {lowered if place % 2 else QUALIFIERS}" for place, q in enumerate(plan)
    ]
    assert [q.lowered for q in plan] == [False, True, False, True]


def test_readme_only_skill_gives_no_query() -> None:
    plan = plan_queries(data([skill("python"), skill("rust", 0.9, "readme")]), CFG)
    assert not any("Rust" in q.q for q in plan)


def test_low_confidence_skill_gives_no_query() -> None:
    assert plan_queries(data([skill("python", 0.2)]), CFG) == []


def test_markup_is_not_a_language_query() -> None:
    plan = plan_queries(data([skill("html", 0.9), skill("python", 0.5)]), CFG)
    assert cores(plan) == [("language_search", "language:Python")]


def test_skill_without_ecosystem_language_is_topic_only() -> None:
    plan = plan_queries(data([skill("docker")]), CFG)
    assert cores(plan) == [("skill_search", "topic:docker")]


def test_framework_paired_with_developers_language_of_its_ecosystem() -> None:
    plan = plan_queries(data([skill("typescript", 0.9), skill("python"), skill("react")]), CFG)
    assert ("skill_search", "topic:react language:TypeScript") in cores(plan)


def test_topic_search_needs_recurring_uncovered_topics() -> None:
    plan = plan_queries(
        data(
            [skill("python")],
            [("developer-tooling", 0.6)],
            topics=[("home-automation", "developer-tools"), ("home-automation",), ("once",)],
        ),
        CFG,
    )
    topic_queries = [c for c in cores(plan) if c[0] == "topic_search"]
    assert topic_queries == [("topic_search", "topic:home-automation")]


def test_budget_split_by_shares() -> None:
    skills = [
        skill(s, 0.9 - i * 0.01)
        for i, s in enumerate(
            [
                "python",
                "typescript",
                "go",
                "rust",
                "java",
                "django",
                "react",
                "fastapi",
                "docker",
                "postgresql",
                "redis",
                "kubernetes",
                "terraform",
            ]
        )
    ]
    interests = [
        ("ai-ml", 0.9),
        ("developer-tooling", 0.8),
        ("web-development", 0.7),
        ("databases", 0.6),
        ("security", 0.5),
    ]
    topics = [("t1", "t2", "t3")] * 2
    plan = plan_queries(data(skills, interests, topics), CFG)
    assert len(plan) == 10
    by_source = [q.source for q in plan]
    assert by_source.count("language_search") == 2
    assert by_source.count("skill_search") == 4
    assert by_source.count("interest_search") == 3
    assert by_source.count("topic_search") == 1


def test_unused_budget_carries_forward_and_wraps() -> None:
    assert allocate(10, CFG.shares, {"language": 5, "skill": 1, "interest": 0, "topic": 0}) == {
        "language": 5,
        "skill": 1,
        "interest": 0,
        "topic": 0,
    }
    assert allocate(10, CFG.shares, {"language": 1, "skill": 9, "interest": 9, "topic": 9}) == {
        "language": 1,
        "skill": 5,
        "interest": 3,
        "topic": 1,
    }


def test_shares_are_weights_when_budget_differs() -> None:
    assert sum(allocate(5, CFG.shares, dict.fromkeys(CFG.shares, 10)).values()) == 5


def test_leftover_slots_go_by_largest_remainder() -> None:
    shares = {"language": 1, "skill": 1, "interest": 1, "topic": 9}
    assert allocate(5, shares, dict.fromkeys(shares, 10)) == {
        "language": 1,  # ties with skill and interest: strategy order
        "skill": 0,
        "interest": 0,
        "topic": 4,
    }


def test_leftover_slots_skip_zero_shares() -> None:
    shares = {"language": 0, "skill": 1, "interest": 1, "topic": 0}
    assert allocate(3, shares, dict.fromkeys(shares, 10)) == {
        "language": 0,
        "skill": 2,
        "interest": 1,
        "topic": 0,
    }


# Skill strategy room for 3 queries; topic room for 1.
CUT = replace(CFG, max_queries=5, shares={"language": 1, "skill": 3, "interest": 0, "topic": 1})
CUT_SKILLS = [
    skill(s, 0.9 - i * 0.01)
    for i, s in enumerate(["python", "django", "react", "docker", "fastapi"])
]
CUT_TOPICS = [("fastapi", "cli")] * 2 + [("fastapi",)]


def test_cut_skill_query_does_not_hide_its_topic() -> None:
    plan = plan_queries(data(CUT_SKILLS, topics=CUT_TOPICS), CUT)
    assert [c for c in cores(plan) if c[0] != "language_search"] == [
        ("skill_search", "topic:django language:Python"),
        ("skill_search", "topic:react"),
        ("skill_search", "topic:docker"),
        ("topic_search", "topic:fastapi"),  # before: excluded, so `cli` took the slot
    ]


def test_planned_skill_query_covers_its_topic() -> None:
    cfg = replace(CUT, max_queries=6, shares={"language": 1, "skill": 4, "interest": 0, "topic": 1})
    plan = plan_queries(data(CUT_SKILLS, topics=CUT_TOPICS), cfg)
    assert ("skill_search", "topic:fastapi language:Python") in cores(plan)
    assert [c for c in cores(plan) if c[0] == "topic_search"] == [("topic_search", "topic:cli")]
    assert plan == plan_queries(data(CUT_SKILLS, topics=CUT_TOPICS), cfg)


def test_deterministic() -> None:
    d = data([skill("python"), skill("django")], [("ai-ml", 0.5)], [("cli", "x")] * 2)
    assert plan_queries(d, CFG) == plan_queries(d, CFG)
    assert len({q.key for q in plan_queries(d, CFG)}) == len(plan_queries(d, CFG))


def test_sparse_profile_gives_empty_plan() -> None:
    assert plan_queries(data(), CFG) == []


@pytest.mark.parametrize(
    ("slug", "expected"), [("cpp", 'language:"C++"'), ("csharp", 'language:"C#"')]
)
def test_multi_character_linguist_names_are_quoted(slug: str, expected: str) -> None:
    assert cores(plan_queries(data([skill(slug)]), CFG))[0][1] == expected


BANDED = replace(CFG, max_queries=20, bands=((20, 999), (1000, None)))


def test_every_query_in_every_band() -> None:
    plan = plan_queries(data([skill("python", 0.9), skill("django", 0.7)]), BANDED)
    assert [(q.core, q.key) for q in plan] == [
        # Provenance is the query without qualifiers: one query in both bands.
        ("language:Python", "language:python@0"),
        ("language:Python", "language:python@1"),
        ("topic:django language:Python", "skill:django@0"),
        ("topic:django language:Python", "skill:django@1"),
    ]
    assert plan[0].q == (
        "language:Python archived:false fork:false is:public pushed:>=2026-04-02 "
        "stars:20..999 -user:octocat"
    )
    assert plan[1].q.endswith(" stars:>=1000 -user:octocat")
    assert [q.band for q in plan] == ["20..999", "1000+", "20..999", "1000+"]


def test_every_second_query_has_a_lower_ceiling_in_every_band() -> None:
    closed = replace(BANDED, bands=((20, 999), (1000, 9999)))
    skills = [skill("python", 0.9), skill("typescript", 0.8)]
    plan = plan_queries(data(skills), closed)
    assert [(q.core, q.q.split("stars:")[1].split()[0], q.lowered) for q in plan] == [
        ("language:Python", "20..999", False),
        ("language:Python", "1000..9999", False),
        ("language:TypeScript", "20..271", True),
        ("language:TypeScript", "1000..4641", True),
    ]
    assert [q.band for q in plan] == ["20..999", "1000..9999"] * 2  # the whole band's label


@pytest.mark.parametrize(
    ("band", "expected"),
    [
        ((1000, None), (1000, 10_000)),
        ((0, 999), (0, 99)),
        ((0, None), (0, None)),
        ((20, 21), (20, 21)),  # nothing left below: the full band
        ((20, 20), (20, 20)),
    ],
)
def test_lower_ceiling(band, expected) -> None:
    assert lower_ceiling(band) == expected


def test_one_band_plans_have_no_band_label() -> None:
    plan = plan_queries(data([skill("python", 0.9)]), CFG)
    assert [q.band for q in plan] == [""]


def test_stored_plan_round_trips_and_older_plans_load() -> None:
    from services.discovery.queries import PlannedQuery

    plan = plan_queries(data([skill("python", 0.9)]), BANDED)
    assert [PlannedQuery(**q.as_json()) for q in plan] == plan
    older = {k: v for k, v in plan[0].as_json().items() if k not in ("band", "lowered")}
    assert PlannedQuery(**older).band == ""  # stored before these were recorded
    assert PlannedQuery(**older).lowered is False


def test_budget_counts_requests() -> None:
    skills = [skill(s, 0.9 - i * 0.01) for i, s in enumerate(["python", "go", "rust", "java"])]
    interests = [("ai-ml", 0.9), ("developer-tooling", 0.8), ("databases", 0.6)]
    plan = plan_queries(data(skills, interests), replace(BANDED, max_queries=9))
    assert len(plan) == 8  # 9 // 2 = 4 queries, each in both bands
    assert len({q.core.rsplit(" stars:", 1)[0] for q in plan}) == 4


def test_default_settings_plan_ten_queries_in_two_bands() -> None:
    cfg = QueryConfig.from_settings()
    assert cfg.max_queries == 20 and cfg.bands == ((20, 999), (1000, None))
    assert [band_label(b) for b in cfg.bands] == ["20..999", "1000+"]


def test_topic_of_a_query_cut_in_a_later_pass_is_still_searched() -> None:
    """CR5-1: a topic counted as covered by a skill query that a later allocation round cuts
    must come back to topic search."""
    from services.discovery.queries import _primary_topic
    from services.profiling.taxonomy import SKILLS_BY_SLUG

    slugs = [
        "django", "react", "fastapi", "docker", "kubernetes",
        "redis", "flask", "terraform", "postgresql", "mongodb",
    ]  # fmt: skip
    skills = [skill(s, 0.9 - i * 0.01) for i, s in enumerate(slugs)]
    ninth, tenth = (_primary_topic(SKILLS_BY_SLUG[s]) for s in slugs[8:])
    recurring = ("x-topic", ninth, tenth)
    cfg = replace(CFG, shares={"language": 2, "skill": 4, "interest": 2, "topic": 2})
    plan = plan_queries(data(skills, topics=[recurring] * 2), cfg)
    searched = {q.core.split()[0].removeprefix("topic:") for q in plan}
    assert set(recurring) <= searched
    assert len({q.core for q in plan}) == len(plan)  # no core planned twice


def test_open_source_is_never_searched() -> None:
    plan = plan_queries(
        data([skill("python")], [("open-source", 0.9), ("ai-ml", 0.5)], [["open-source"]] * 2), CFG
    )
    assert not any("open-source" in q.q for q in plan)
    interests = [q for q in plan if q.source == "interest_search"]
    assert interests[0].key == "interest:ai-ml"


def test_goals_and_own_skills_take_turns() -> None:
    own = data([skill("python", 0.9), skill("sql", 0.8), skill("django", 0.7), skill("docker")])
    plan = plan_queries(replace(own, goals=("rust", "fastapi")), CFG)
    keys = [q.key for q in plan if q.source in ("language_search", "skill_search")]
    assert keys[:2] == ["language:python", "language:rust"]
    assert [k for k in keys if k.startswith("skill:")] == [
        "skill:docker",
        "skill:fastapi",
        "skill:django",
    ]
    # Interest searches stay with the strongest own language.
    assert plan_queries(replace(own, goals=()), CFG) == plan_queries(own, CFG)


def test_a_goal_is_searched_whatever_the_evidence() -> None:
    readme_only = data([skill("rust", 0.2, "readme")])
    assert plan_queries(readme_only, CFG) == []
    assert cores(plan_queries(replace(readme_only, goals=("rust", "gone")), CFG)) == [
        ("language_search", "language:Rust")
    ]


def test_a_goal_that_is_an_own_skill_is_searched_once() -> None:
    plan = plan_queries(replace(data([skill("python")]), goals=("python",)), CFG)
    assert [q.key for q in plan] == ["language:python"]


def test_a_topic_of_a_hidden_entry_is_not_searched() -> None:
    own = data([skill("python")], topics=[["react", "cli", "compilers-xyz"]] * 2)
    keys = {q.key for q in plan_queries(own, CFG)}
    assert {"topic:react", "topic:cli"} <= keys
    hiding = replace(
        own,
        hidden_skills=frozenset({"react"}),
        hidden_interests=frozenset({"developer-tooling"}),
    )
    assert keys - {q.key for q in plan_queries(hiding, CFG)} == {"topic:react", "topic:cli"}


def test_a_plan_without_lowered_ceilings_asks_the_same_queries() -> None:
    given = data([skill("python", 0.9), skill("django", 0.7)], [("developer-tooling", 0.6)])
    plan, full = plan_queries(given, CFG), plan_queries(given, replace(CFG, lowering=False))
    assert [q.key for q in full] == [q.key for q in plan]
    assert not any(q.lowered for q in full)
    assert [q.q for q in full] == [f"{q.core} {QUALIFIERS}" for q in plan]
