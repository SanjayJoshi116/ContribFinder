"""Recommendation reasons from signal evidence (spec: recommendation-explanations; design D6).

Pure. One reason per non-zero signal; its text is filled only from that signal's evidence, so
nothing is claimed that scoring did not use. Shares and confidences become words: no "%".
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from services.matching.signals import Signal
from services.profiling.taxonomy import MARKUP
from services.text import in_sentence, join_names

ORDER = (
    "skill",
    "language",
    "framework",
    "interest",
    "issue_availability",
    "difficulty",
    "activity",
    "openness",
)
# Recommendation reason type per signal, where the two differ.
REASON_TYPES = {"issue_fit": "issue_availability", "difficulty_fit": "difficulty"}

ACTIVITY_TEXT = {
    "recently_active": "Recently active",
    "moderately_active": "Moderately active",
    "low_activity": "Low recent activity",
}
OPENNESS_TEXT = {
    "contributing": "a contributing guide",
    "good_first_issue": "good first issue labels",
    "help_wanted": "help wanted labels",
    "issue_templates": "issue templates",
}


CONTRIBUTION_TYPE_TEXT = {
    "code": "code",
    "documentation": "documentation",
    "testing": "testing",
    "bug_fix": "bug fix",
    "feature": "feature",
    "devops": "DevOps",
    "design": "design",
}


@dataclass(frozen=True)
class Reason:
    type: str
    text: str
    weight: float
    detail: dict[str, Any]


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _names(items: Sequence[Mapping[str, Any]]) -> str:
    return join_names([i["name"] for i in items])


def _split_goals(
    items: Sequence[Mapping[str, Any]],
) -> tuple[list[Mapping[str, Any]], list[Mapping[str, Any]]]:
    """What the user has shown, and what rests on a learning goal: never named together."""
    return [i for i in items if not i.get("goal")], [i for i in items if i.get("goal")]


def _without_markup(items: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """HTML and CSS are in nearly every web project: named only when nothing else is."""
    return [i for i in items if i["slug"] not in MARKUP]


def _to_learn(goals: Sequence[Mapping[str, Any]]) -> str:
    return f"{_names(goals)}, which you want to learn"


def _also_to_learn(goals: Sequence[Mapping[str, Any]]) -> str:
    return f"; also uses {_to_learn(goals)}" if goals else ""


def _skill(items: Sequence[Mapping[str, Any]]) -> str:
    shown, goals = _split_goals(items)
    named = _without_markup(shown)
    if goals or named:
        shown = named
    if not shown:
        return f"Uses {_to_learn(goals)}"
    return f"Shares {_names(shown)} with your profile{_also_to_learn(goals)}"


def _language(items: Sequence[Mapping[str, Any]]) -> str:
    first, rest = items[0], items[1:]
    share = first["share"] or 0.0
    how = "mainly" if share >= 0.5 else "partly"
    confidence = first["confidence"]
    if first.get("goal"):
        known = "which you want to learn"
    elif confidence >= 0.7:
        known = "one of your strongest languages"
    elif confidence >= 0.4:
        known = "a language you use"
    else:
        known = "a language you have touched"
    text = f"Written {how} in {first['name']}, {known}"
    shown, goals = _split_goals(rest)
    if shown := _without_markup(shown):
        text += f"; also uses {_names(shown)}"
    return text + _also_to_learn(goals)


def _your_repositories(n: int) -> str:
    return "one of your repositories" if n == 1 else f"{n} of your repositories"


def _framework(items: Sequence[Mapping[str, Any]]) -> str:
    shown, goals = _split_goals(items)
    if not shown:
        return f"Uses {_to_learn(goals)}"
    first = shown[0]
    text = f"Uses {_names(shown)}"
    if first["repo_count"]:
        where = _your_repositories(first["repo_count"])
        if len(shown) == 1:
            text += f", which appears in {where}"
        else:
            text += f"; {first['name']} appears in {where}"
    return text + _also_to_learn(goals)


def _interest(items: Sequence[Mapping[str, Any]]) -> str:
    first = items[0]
    via = f'topic "{first["match"]}"' if first["via"] == "topic" else f'mentions "{first["match"]}"'
    text = f"Matches your interest in {in_sentence(first['name'])} ({via})"
    if len(items) > 1:
        text += f"; also {join_names([in_sentence(i['name']) for i in items[1:]])}"
    return text


def _activity(items: Sequence[Mapping[str, Any]]) -> str:
    facts = items[0]
    text = ACTIVITY_TEXT.get(facts["label"], "Activity observed")
    details = []
    if facts.get("days_since_push") is not None:
        days = facts["days_since_push"]
        details.append("pushed today" if days == 0 else f"last push {_plural(days, 'day')} ago")
    if facts.get("commits_90d"):
        details.append(f"{_plural(facts['commits_90d'], 'commit')} in 90 days")
    if facts.get("prs_merged_90d"):
        details.append(f"{_plural(facts['prs_merged_90d'], 'merged pull request')} in 90 days")
    return f"{text}: {', '.join(details)}" if details else text


def _openness(items: Sequence[Mapping[str, Any]]) -> str:
    return f"Has {join_names([OPENNESS_TEXT[i['flag']] for i in items])}"


def _issue_availability(items: Sequence[Mapping[str, Any]]) -> str:
    """Says how the issues matched: technologies, approachability labels only, or both.
    Evidence stored before ``technology_count`` existed reads as all technology-matched."""
    facts = items[0]
    count = facts["count"]
    by_technology = facts.get("technology_count", count)
    if by_technology == count:
        text = (
            "1 open issue mentions technologies you use"
            if count == 1
            else f"{count} open issues mention technologies you use"
        )
    elif by_technology == 0:
        text = (
            "1 open issue is labeled good first issue or help wanted"
            if count == 1
            else f"{count} open issues are labeled good first issue or help wanted"
        )
    else:
        text = f"{count} relevant open issues, {by_technology} mentioning technologies you use"
    known = [(t, n) for t, n in facts["by_type"].items() if t in CONTRIBUTION_TYPE_TEXT]
    if known:
        kind, n = min(known, key=lambda tn: (-tn[1], tn[0]))
        text += f", including {_plural(n, f'{CONTRIBUTION_TYPE_TEXT[kind]} issue')}"
    return text


def _difficulty(items: Sequence[Mapping[str, Any]]) -> str:
    facts = items[0]
    level, count = facts["best"], facts["count"]
    if count == 1:
        return f"1 issue looks {level}-level (estimated)"
    return f"Some issues look {level}-level (estimated)"


TEMPLATES: dict[str, Callable[[Sequence[Mapping[str, Any]]], str]] = {
    "skill": _skill,
    "language": _language,
    "framework": _framework,
    "interest": _interest,
    "activity": _activity,
    "openness": _openness,
    "issue_availability": _issue_availability,
    "difficulty": _difficulty,
}


def as_json(found: Sequence[Reason]) -> list[dict[str, Any]]:
    """Reasons kept on a row that has no recommendation (search result, saved project)."""
    return [{"type": r.type, "text": r.text, "detail": r.detail} for r in found]


def reasons(signals: Mapping[str, Signal], parts: Mapping[str, float]) -> list[Reason]:
    """Reasons for every signal that adds to the score and has evidence, highest contribution
    first. ``parts`` are the contributions the score sums (``Scored.parts``, relevance scaling
    included): a signal the configuration weights 0, or whose contribution rounds to 0 as
    stored, gets no reason, whatever its value."""
    result = [
        Reason(
            type=REASON_TYPES.get(name, name),
            text=TEMPLATES[REASON_TYPES.get(name, name)](signal.evidence),
            weight=weight,
            detail={"items": [dict(item) for item in signal.evidence]},
        )
        for name, signal in signals.items()
        if (weight := round(parts.get(name, 0.0), 4)) > 0 and signal.evidence
    ]
    result.sort(key=lambda r: (-r.weight, ORDER.index(r.type)))
    return result
