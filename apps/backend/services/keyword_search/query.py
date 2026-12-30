"""The keyword of a search and the GitHub queries it becomes, or the one project it names. Pure."""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import datetime
from urllib.parse import urlsplit

from services.discovery.queries import QueryConfig, SkillSignal, language_qualifiers, qualifiers

MIN_LENGTH = 2
MAX_LENGTH = 100
MAX_WORDS = 5
# Languages the targeted query asks for at once: GitHub finds repositories in any of them.
MAX_LANGUAGES = 3
_WORD = re.compile(r"[\w.+#-]+")
MAX_INPUT_LENGTH = 500  # an address is longer than the owner/name kept of it
# What GitHub allows; both become part of a request path.
_OWNER = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}")
_NAME = re.compile(r"[A-Za-z0-9._-]{1,100}")


def project(text: str) -> str | None:
    """``owner/name`` when the text names one GitHub project, by name or by address (the rest of
    its path is ignored), else None. A keyword never holds a slash, so the two cannot mix."""
    text = text.strip()
    if text.lower().startswith(("github.com/", "www.github.com/")):
        text = f"https://{text}"
    parts = text.split("/")
    if "://" in text:
        try:
            address = urlsplit(text)
        except ValueError:
            return None
        if address.scheme not in ("http", "https") or address.netloc.lower() not in (
            "github.com",
            "www.github.com",
        ):
            return None
        parts = address.path.split("/")[1:3]
        if len(parts) == 2:
            parts[1] = parts[1].removesuffix(".git")
    if len(parts) != 2 or parts[1] in (".", ".."):
        return None
    owner, name = parts
    return f"{owner}/{name}" if _OWNER.fullmatch(owner) and _NAME.fullmatch(name) else None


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
