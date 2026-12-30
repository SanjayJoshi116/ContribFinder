"""Offers to work on an issue (spec: issue-ingestion "Offers to work on an issue"). Pure: takes a
comment, returns only whether it is one."""

from __future__ import annotations

import re

from services.profiling.text import strip_code_fences, strip_html_comments


def _not_after(*words: str) -> str:
    return "".join(rf"(?<!\b{word}\s)" for word in words)


# Never ``\s*`` at a line start: it runs over line breaks, so many blank lines take quadratic time.
# First person only: "you can take this" is a member's answer, not an offer.
_THIS = r"(?:this|it|that|the (?:issue|bug|problem))\b"
_WORK = rf"(?:work on|help|take|pick|contribute|fix|handle|implement|tackle|give {_THIS})"
_REPAIR = r"(?:fix|handle|implement|solve)"
# "How can I fix this?" asks for help.
_NO_QUESTION = _not_after("how", "where", "what", "when", "which", "why", "until")
# "not sure if I can fix this" doubts, and "I can fix this by downgrading" is a workaround; "let me
# know if I can take this" is an offer.
_NO_DOUBT = _NO_QUESTION + _not_after("if", "whether")
_NO_WORKAROUND = r"(?! (?:by|with|using|when|after|locally|temporarily)\b)"
_OFFERS = re.compile(
    rf"\bi(?:'d| would) (?:like|love|be happy|be glad) to {_WORK}\b"
    rf"|{_NO_QUESTION}\b(?:can|may|could) i (?:please )?"
    r"(?:work on|take(?! a (?:look|screenshot)\b)|pick (?:this|it|up)|contribute|tackle|help with"
    rf"|give {_THIS})\b"
    rf"|{_NO_DOUBT}\b(?:can|may|could) i (?:please )?(?:try to )?{_REPAIR} {_THIS}{_NO_WORKAROUND}"
    r"|\b(?:can|may|could) i be assigned\b"
    rf"|{_NO_QUESTION}\bi(?:'ll| will| can) (?:work on|take|pick|tackle) (?:this|it)\b"
    rf"|{_NO_DOUBT}\bi(?:'ll| will| can) {_REPAIR} (?:this|it)\b{_NO_WORKAROUND}"
    rf"|{_NO_QUESTION}\bi(?:'ll| will| can) (?:open|submit|send|make|create|raise) an? (?:[\w-]+ )?"
    r"(?:pr|pull request|patch)\b"
    r"|\bi(?:'m| am) (?:working on|going to (?:work on|fix|implement)) (?:this|it)\b"
    r"|\bassign (?:this |it )?(?:to )?me\b"
    r"|^[^\S\n]*(?:/assign|\.take)[^\S\n]*$",
    re.IGNORECASE | re.MULTILINE,
)
_QUOTED = re.compile(r"^[^\S\n]*>.*$", re.MULTILINE)


def is_offer(comment: str) -> bool:
    """Whether the writer offers to work on the issue, outside quoted lines and code."""
    text = strip_code_fences(strip_html_comments(comment)).replace("\u2019", "'")
    return bool(_OFFERS.search(_QUOTED.sub("", text)))
