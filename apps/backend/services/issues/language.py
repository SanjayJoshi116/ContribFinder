"""Which language or script many of a repository's issue titles are written in (spec:
issue-ingestion "Language of a repository's issues"). Pure. It sees scripts only: Spanish or German
titles look like English ones. Shown, never scored."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Sequence

from repositories.models import IssueLanguage

# In order: Japanese and Korean titles also hold Han characters.
_SCRIPTS = (
    (IssueLanguage.JAPANESE, re.compile(r"[\u3040-\u30ff]")),
    (IssueLanguage.KOREAN, re.compile(r"[\u1100-\u11ff\uac00-\ud7af]")),
    (IssueLanguage.CHINESE, re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")),
    (IssueLanguage.CYRILLIC, re.compile(r"[\u0400-\u04ff]")),
    (IssueLanguage.ARABIC, re.compile(r"[\u0620-\u064a\u066e-\u06d3]")),
    (IssueLanguage.HEBREW, re.compile(r"[\u05d0-\u05ea]")),
    (IssueLanguage.GREEK, re.compile(r"[\u0370-\u03ff]")),
    (IssueLanguage.DEVANAGARI, re.compile(r"[\u0900-\u097f]")),
    (IssueLanguage.THAI, re.compile(r"[\u0e00-\u0e7f]")),
)
MIN_CHARACTERS = 2  # one alone is usually a symbol ("λ")
MIN_ISSUES = 5
MIN_SHARE = 0.3


def issue_language(titles: Sequence[str]) -> str:
    """The language or script of at least ``MIN_SHARE`` of the titles, or ``""``."""
    if len(titles) < MIN_ISSUES:
        return ""
    counts = Counter(found for title in titles if (found := _script(title)))
    if not counts:
        return ""
    language, count = counts.most_common(1)[0]
    return language if count >= MIN_SHARE * len(titles) else ""


def _script(title: str) -> str | None:
    for language, characters in _SCRIPTS:
        if len(characters.findall(title)) >= MIN_CHARACTERS:
            return language.value
    return None
