"""The keyword of a search and the GitHub queries it becomes. Pure."""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import datetime

from services.discovery.queries import QueryConfig, SkillSignal, language_qualifiers, qualifiers

MIN_LENGTH = 2
MAX_LENGTH = 100
MAX_WORDS = 5
# Languages the targeted query asks for at once: GitHub finds repositories in any of them.
MAX_LANGUAGES = 3
_WORD = re.compile(r"[\w.+#-]+")


def normalize(text: str) -> str | None:
    """The keyword with single spaces, or None when it is not one. Quotes and colons are
    refused, so no word can leave its quotes or become a search qualifier."""
    words = text.split()
    keyword = " ".join(words)
    if not MIN_LENGTH <= len(keyword) <= MAX_LENGTH or len(words) > MAX_WORDS:
        return None
    if not all(_WORD.fullmatch(word) and any(c.isalnum() for c in word) for word in words):
        return None
    return keyword


def plan(
    keyword: str, skills: Sequence[SkillSignal], *, login: str, now: datetime, cfg: QueryConfig
) -> list[str]:
    """Per star band: the keyword in the developer's strongest languages (when there are any),
    then, after every band, the keyword alone. Words are quoted: ``OR`` or a leading ``-`` is
    text, never an operator."""
    text = " ".join(f'"{word}"' for word in keyword.split())
    languages = language_qualifiers(skills, cfg.min_skill_confidence, MAX_LANGUAGES)
    cores = [" ".join([text, *languages]), text] if languages else [text]
    return [f"{core} {qualifiers(login, now, cfg, band)}" for core in cores for band in cfg.bands]
