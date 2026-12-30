"""Technologies an issue mentions (spec: issue-analysis; design D4). Pure.

Uses the skill catalog and its context rules: ambiguous words ("Go", "Rust") count in labels,
which are curated tags like a README's tech section, but never in free text (title, body), and
never as a label's scope ("C-bug" is category "bug", not C). The body comes without HTML comments
(template hints, removed by ``analysis.IssueInput``); its fenced code blocks and version lines
are left out here: they say what the reporter ran, not what the work is about.
Markup (HTML, CSS) is left out: nearly every web issue mentions it, so it says little about the
work, and it would inflate both technology matches and the difficulty technology count.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from services.profiling.readme import ALL_MATCHER, PLAIN_MATCHER
from services.profiling.taxonomy import MARKUP
from services.profiling.text import plain_text, strip_code_fences

from . import labels

TITLE = "title"
LABEL = "label"
BODY = "body"

_NUMBER = re.compile(r"\bv?\d+(?:\.(?:\d+|x))*\S*", re.IGNORECASE)
_DOTTED = re.compile(r"\bv?\d+\.(?:\d|x\b)", re.IGNORECASE)
# "1." before a step and "#123" are no versions.
_NOT_A_VERSION = re.compile(r"^\s*(?:[-*+>]\s+)*\d+[.)]\s+|#\d+")
_VERSION = re.compile(r"\bversions?\b", re.IGNORECASE)
# Words a version line has besides the program: the environment, and small words.
_FORM_WORDS = re.compile(
    r"\b(?:versions?|os|operating system|environment|browser|platform|windows|linux|macos|ubuntu"
    r"|installed|image|official|applicable|system|info|runtime|package|manager"
    r"|via|using|the|and|or|on|in|with|of|e|g|if)\b",
    re.IGNORECASE,
)
# Chinese, Japanese and Korean are written without spaces: each character counts as a word.
_WORD = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]|[^\W\d_]{2,}")
VERSION_LINE_WORDS = 3


def is_version_line(line: str) -> bool:
    """A line that states or asks for an installed version ("### Node.js Version", "- Python:
    3.12"): a number or the word "version", and hardly anything else. A sentence that mentions
    a version has more words and stays. A whole number says less: with one, only the program's
    name may stand in the line ("Node.js 20", not "Fails on Node.js 20")."""
    line = _NOT_A_VERSION.sub(" ", line)
    allowed = VERSION_LINE_WORDS
    if not (_VERSION.search(line) or _DOTTED.search(line)):
        if not _NUMBER.search(line):
            return False
        allowed = 0
        line = line.lower()
        for name in PLAIN_MATCHER.find(line).values():
            line = line.replace(name, " ")
    rest = _FORM_WORDS.sub(" ", _NUMBER.sub(" ", line))
    return len(_WORD.findall(rest)) <= allowed


def _prose(body: str) -> str:
    lines = strip_code_fences(body).splitlines()
    return plain_text("\n".join(line for line in lines if not is_version_line(line)))


def detect(title: str, raw_labels: Iterable[str], body: str) -> list[dict[str, str]]:
    """``[{slug, source}]`` in order of first appearance: title, then labels, then body
    (``IssueInput.body``, HTML comments removed: call through ``analysis.analyze``).
    A technology keeps the first place it was found."""
    found: dict[str, str] = {}
    for slug in PLAIN_MATCHER.find(title):
        found.setdefault(slug, TITLE)
    for label in raw_labels:
        parts = labels.parts(label)
        # A scope word is never a technology ("C-bug", "lang: go"); any other scope may be one
        # ("Rust: async", "go/rust").
        known_scope = labels.scoped_by(parts.scope, labels.SCOPE_WORDS)
        tagged = parts.value if known_scope else parts.full
        for slug in [*ALL_MATCHER.find(tagged), *PLAIN_MATCHER.find(parts.full)]:
            found.setdefault(slug, LABEL)
    for slug in PLAIN_MATCHER.find(_prose(body)):
        found.setdefault(slug, BODY)
    return [
        {"slug": slug, "source": source} for slug, source in found.items() if slug not in MARKUP
    ]
