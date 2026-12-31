"""Helpers for system-check tests."""

from collections.abc import Iterable
from typing import Any

from django.core.checks import CheckMessage


def ids(messages: Iterable[CheckMessage]) -> list[str]:
    """The check ids of ``messages``, in order."""
    return [m.id for m in messages if m.id is not None]


def use_production_values(settings: Any) -> None:
    """Turn the production start checks on, with values they accept (the test settings' are not)."""
    settings.RUN_STARTUP_CHECKS = True
    settings.SECRET_KEY = "k" * 50
    settings.FRONTEND_URL = "https://app.example.com"
    settings.GITHUB_OAUTH_REDIRECT_URI = "https://app.example.com/api/v1/auth/github/callback"
