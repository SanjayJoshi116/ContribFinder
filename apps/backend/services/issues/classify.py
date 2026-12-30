"""Contribution type and difficulty of an issue (spec: issue-analysis; design D4). Pure.

Contribution type: canonical labels decide first, in a fixed priority order; title keywords
only when no label applies, the earliest in the title winning (so a ``[Bug]:`` prefix beats a
later "docs"); words asking for a feature at the start of the title only when no other keyword
applies; otherwise ``unknown``.

Difficulty: every signal votes for a level or abstains. A level wins only with at least
``min_votes`` votes (configured, never fewer than two) and no vote for another level, so a
label alone never decides and contradicting signals give ``unknown``. ``beginner`` also needs a
label or documentation work among its votes: a short text about one technology says nothing about
how hard the work is. The evidence lists every signal, including abstentions.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from issues.models import ContributionType as CT
from issues.models import Difficulty
from issues.models import DifficultySignal as S
from services.profiling.text import strip_code_fences

from . import labels as L

# Canonical label -> contribution type, highest priority first.
LABEL_TYPES: tuple[tuple[str, str], ...] = (
    (L.BUG, CT.BUG_FIX),
    (L.DOCUMENTATION, CT.DOCUMENTATION),
    (L.TESTING, CT.TESTING),
    (L.INFRASTRUCTURE, CT.DEVOPS),
    (L.DESIGN, CT.DESIGN),
    (L.ENHANCEMENT, CT.FEATURE),
    (L.REFACTORING, CT.CODE),
    (L.PERFORMANCE, CT.CODE),
    (L.SECURITY, CT.CODE),
    (L.FRONTEND, CT.CODE),
    (L.BACKEND, CT.CODE),
)

# Title keywords per contribution type, used when no label decides. The keyword earliest in the
# title wins; this order only breaks a tie at the same position.
KEYWORD_TYPES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (CT.DOCUMENTATION, ("docs", "doc", "documentation", "readme", "typo", "typos", "docstring")),
    (CT.TESTING, ("test", "tests", "testing", "coverage")),
    (CT.DEVOPS, ("ci", "docker", "dockerfile", "workflow", "github actions", "pipeline")),
    (
        CT.BUG_FIX,
        ("bug", "bugs", "crash", "crashes", "error", "fails", "failing", "broken", "exception"),
    ),
)


def _keyword_pattern(words: Sequence[str]) -> re.Pattern[str]:
    alternation = "|".join(re.escape(w) for w in words)
    return re.compile(rf"(?<![\w-])(?:{alternation})(?![\w-])", re.IGNORECASE)


# "[Feature] ...", "feat(cli): ...", "Feature request: ..." or a verb at the start of the title.
_FEATURE = re.compile(
    r"^\W*(?:(feature request|feature|feat|enhancement|fr)(?:\([^)]*\))?!?\s*[\]:\uff1a\u3011]"
    r"|(add|support|implement|allow)\b(?!\s*:))",
    re.IGNORECASE,
)

_KEYWORDS = [(ctype, _keyword_pattern(words)) for ctype, words in KEYWORD_TYPES]

# Difficulty-indicating label forms (after normalization and scope stripping).
DIFFICULTY_LABELS: dict[str, str] = {
    form: Difficulty(level) for form, level in L.DIFFICULTY_FORMS.items()
}
LEVELS = (Difficulty.BEGINNER, Difficulty.INTERMEDIATE, Difficulty.ADVANCED)


def contribution_type(canonical: Sequence[str], title: str) -> tuple[str, dict[str, Any]]:
    """``(type, evidence)``; evidence names the label or keyword that decided it."""
    present = set(canonical)
    for label, ctype in LABEL_TYPES:
        if label in present:
            return str(ctype), {"by": "label", "value": label}
    found = [(m.start(), ctype, m) for ctype, p in _KEYWORDS if (m := p.search(title))]
    if found:
        # min keeps the first of equal starts, so _KEYWORDS order breaks a tie.
        _, ctype, match = min(found, key=lambda f: f[0])
        return str(ctype), {"by": "keyword", "value": match.group(0).lower()}
    if feature := _FEATURE.match(title):
        word = feature.group(1) or feature.group(2)
        return str(CT.FEATURE), {"by": "keyword", "value": word.lower()}
    return str(CT.UNKNOWN), {}


def _vote(signal: S, vote: str | None, value: Any) -> dict[str, Any]:
    return {"signal": str(signal), "vote": str(vote) if vote else None, "value": value}


# The signals that can vote for each level (``difficulty`` below). A level needs
# ``min_votes`` agreeing votes, so these capacities bound the setting (core.E040, core.W004).
LEVEL_VOTERS: dict[str, tuple[str, ...]] = {
    Difficulty.BEGINNER: (S.LABEL, S.BODY_LENGTH, S.TECHNOLOGY_COUNT, S.CONTRIBUTION_TYPE),
    Difficulty.INTERMEDIATE: (S.LABEL, S.TECHNOLOGY_COUNT),
    Difficulty.ADVANCED: (S.LABEL, S.BODY_LENGTH, S.TECHNOLOGY_COUNT, S.COMMENTS),
}
# ``beginner`` needs a vote of one of these; the other signals only support it.
BEGINNER_EVIDENCE = (S.LABEL, S.CONTRIBUTION_TYPE)
MAX_LEVEL_VOTES = max(len(voters) for voters in LEVEL_VOTERS.values())


def _label_votes(raw: Sequence[str]) -> list[dict[str, Any]]:
    """One vote per level the labels indicate (labels naming two levels contradict)."""
    found: dict[str, str] = {}  # level -> raw label that indicated it
    for name in raw:
        if L.category(name) == L.GOOD_FIRST_ISSUE:
            found.setdefault(Difficulty.BEGINNER, name)
        p = L.parts(name)
        if p.scope and not L.scoped_by(p.scope, L.DIFFICULTY_SCOPES):
            continue  # "Priority: Medium" is about urgency, not the work
        if (level := DIFFICULTY_LABELS.get(p.value)) is not None:
            found.setdefault(level, name)
    if not found:
        return [_vote(S.LABEL, None, None)]
    return [_vote(S.LABEL, level, found[level]) for level in LEVELS if level in found]


def difficulty(
    *,
    raw_labels: Sequence[str],
    body: str,
    technology_count: int,
    contribution_type: str,
    comments: int,
    thresholds: Mapping[str, int],
) -> tuple[str, dict[str, Any]]:
    """``(level, evidence)``. ``body`` is ``IssueInput.body`` (HTML comments removed): call
    through ``analysis.analyze``. Signals: difficulty labels; description length (short votes
    beginner, long advanced, empty abstains); technologies mentioned (one votes beginner,
    ``several_technologies`` or more intermediate, ``many_technologies`` or more advanced, none
    or a count between one and ``several_technologies`` abstains); a documentation
    contribution votes beginner; a long discussion votes advanced."""
    signals = _label_votes(raw_labels)

    # Pasted logs sit in fenced code blocks: not the description (HTML comments are already
    # gone, ``IssueInput``).
    length = len(strip_code_fences(body).strip())
    body_vote: str | None = None  # an empty description says nothing about the work
    if 0 < length < thresholds["short_body"]:
        body_vote = Difficulty.BEGINNER
    elif length > thresholds["long_body"]:
        body_vote = Difficulty.ADVANCED
    signals.append(_vote(S.BODY_LENGTH, body_vote, length))

    tech_vote: str | None = None
    if technology_count >= thresholds["many_technologies"]:
        tech_vote = Difficulty.ADVANCED
    elif technology_count >= thresholds["several_technologies"]:
        tech_vote = Difficulty.INTERMEDIATE
    elif technology_count == 1:
        tech_vote = Difficulty.BEGINNER
    signals.append(_vote(S.TECHNOLOGY_COUNT, tech_vote, technology_count))

    type_vote = Difficulty.BEGINNER if contribution_type == CT.DOCUMENTATION else None
    signals.append(_vote(S.CONTRIBUTION_TYPE, type_vote, contribution_type))

    discussion_vote = Difficulty.ADVANCED if comments >= thresholds["long_discussion"] else None
    signals.append(_vote(S.COMMENTS, discussion_vote, comments))

    votes = {str(level): sum(s["vote"] == level for s in signals) for level in LEVELS}
    voted = [level for level, count in votes.items() if count]
    decided = len(voted) == 1 and votes[voted[0]] >= thresholds["min_votes"]
    if decided and voted[0] == Difficulty.BEGINNER:
        decided = any(s["vote"] and s["signal"] in BEGINNER_EVIDENCE for s in signals)
    level = voted[0] if decided else Difficulty.UNKNOWN
    return str(level), {"signals": signals, "votes": votes, "thresholds": dict(thresholds)}
