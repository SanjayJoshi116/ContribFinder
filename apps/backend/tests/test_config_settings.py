"""Settings helpers and settings-level behavior (Bug_Backlog.md batch 26, CFG-1...CFG-10)."""

import os
import runpy
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import override_settings
from rest_framework import exceptions

from config.exceptions import api_exception_handler
from config.settings.base import env, env_json, env_mapping, env_text, env_words
from core.checks import misspelled_settings_check

from .checks_helpers import ids


def test_env_mapping_merges_an_object_over_the_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CF_TEST_MAPPING", '{"b": 3}')
    assert env_mapping("CF_TEST_MAPPING", {"a": 1, "b": 2}) == {"a": 1, "b": 3}


def test_env_mapping_without_a_value_returns_a_copy_of_the_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("CF_TEST_MAPPING", raising=False)
    defaults = {"a": 1}
    result = env_mapping("CF_TEST_MAPPING", defaults)
    assert result == defaults
    assert result is not defaults


@pytest.mark.parametrize("raw", ["[1, 4]", '"x"', "not json", "3"])
def test_env_mapping_refuses_anything_but_an_object_naming_the_setting(
    monkeypatch: pytest.MonkeyPatch, raw: str
) -> None:
    monkeypatch.setenv("CF_TEST_MAPPING", raw)
    with pytest.raises(
        ImproperlyConfigured, match=r"CF_TEST_MAPPING (must be a JSON object|is not valid JSON)"
    ):
        env_mapping("CF_TEST_MAPPING", {"a": 1})


@pytest.mark.parametrize(
    ("raw", "words"),
    [
        ("", []),
        ("read:user", ["read:user"]),
        ("read:user user:email", ["read:user", "user:email"]),
        ("read:user,user:email", ["read:user", "user:email"]),
        (" read:user, user:email ", ["read:user", "user:email"]),
    ],
)
def test_env_words_splits_on_spaces_and_commas(
    monkeypatch: pytest.MonkeyPatch, raw: str, words: list[str]
) -> None:
    monkeypatch.setenv("CF_TEST_WORDS", raw)
    assert env_words("CF_TEST_WORDS") == words


def test_a_structured_detail_goes_to_details_not_into_the_message() -> None:
    response = api_exception_handler(exceptions.NotFound({"repository": "gone"}), {})
    error = response.data["error"]
    assert error["code"] == "not_found"
    assert error["message"] == "Not found."
    assert error["details"] == {"repository": "gone"}


def test_only_database_url_is_taken_from_the_dotenv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from config.settings.base import _dotenv_value

    dotenv = tmp_path / ".env"
    dotenv.write_text("export REDIS_URL=redis://x:6379/1\nDATABASE_URL='postgres://u:p@h/db'\n")
    monkeypatch.delenv("REDIS_URL", raising=False)
    assert _dotenv_value(dotenv, "DATABASE_URL") == "postgres://u:p@h/db"
    assert _dotenv_value(dotenv, "MISSING") is None
    assert "REDIS_URL" not in os.environ


def test_a_list_detail_becomes_the_message() -> None:
    response = api_exception_handler(exceptions.NotFound(["gone", "really"]), {})
    assert response.data["error"] == {"code": "not_found", "message": "gone really"}


@pytest.mark.parametrize("raw", ["", "  "])
def test_a_blank_json_setting_means_the_defaults(monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    monkeypatch.setenv("CF_TEST_MAPPING", raw)
    assert env_mapping("CF_TEST_MAPPING", {"a": 1}) == {"a": 1}


def test_sql_is_never_logged() -> None:
    logging_config: dict[str, Any] = settings.LOGGING
    assert logging_config["loggers"]["django.db.backends"]["level"] == "INFO"


def test_env_json_names_the_setting_on_invalid_json(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CF_TEST_JSON", "[1, 2")
    with pytest.raises(ImproperlyConfigured, match="CF_TEST_JSON is not valid JSON"):
        env_json("CF_TEST_JSON", None)


def test_unacknowledged_messages_outlive_the_longest_retry_countdown() -> None:
    options = settings.CELERY_BROKER_TRANSPORT_OPTIONS
    assert options["visibility_timeout"] > settings.GITHUB_MAX_RETRY_DELAY
    assert options["socket_timeout"] >= 2.0


# --- Unreadable, blank and misspelled settings (change name-the-wrong-setting) ------------


@pytest.mark.parametrize(
    ("read", "raw", "value"),
    [
        (env.int, "20", 20),
        (env.int, " 20 ", 20),
        (env.int, "-1", -1),
        (env.float, "0.5", 0.5),
        (env.float, "3", 3.0),
        *((env.bool, raw, True) for raw in ("true", "ON", "Yes", "y", "ok", "1", " true ")),
        *((env.bool, raw, False) for raw in ("false", "OFF", "No", "n", "0")),
    ],
)
def test_numbers_and_switches(
    monkeypatch: pytest.MonkeyPatch, read: Callable[[str], object], raw: str, value: object
) -> None:
    monkeypatch.setenv("CF_TEST", raw)
    assert read("CF_TEST") == value


@pytest.mark.parametrize("raw", [None, "", "  "])
def test_a_blank_number_or_switch_means_the_default(
    monkeypatch: pytest.MonkeyPatch, raw: str | None
) -> None:
    if raw is None:
        monkeypatch.delenv("CF_TEST", raising=False)
    else:
        monkeypatch.setenv("CF_TEST", raw)
    assert env.int("CF_TEST", default=7) == 7
    assert env.float("CF_TEST", default=0.5) == 0.5
    assert env.bool("CF_TEST", default=True) is True
    assert env_text("CF_TEST", "fallback") == "fallback"


@pytest.mark.parametrize(
    ("read", "raw", "expected"),
    [
        (env.int, "s3cret", "a whole number"),
        (env.int, "1.5", "a whole number"),
        (env.int, "20 # comment", "a whole number"),
        (env.float, "5s", "a number"),
        (env.float, "nan", "a number"),
        (env.float, "inf", "a number"),
        (env.bool, "enabled", "true or false"),
    ],
)
def test_an_unreadable_value_names_the_setting_and_not_the_value(
    monkeypatch: pytest.MonkeyPatch, read: Callable[..., object], raw: str, expected: str
) -> None:
    monkeypatch.setenv("CF_TEST", raw)
    with pytest.raises(ImproperlyConfigured) as raised:
        read("CF_TEST", default=1)
    assert str(raised.value) == f"CF_TEST must be {expected}."


def _base(monkeypatch: pytest.MonkeyPatch, **values: str) -> dict[str, Any]:
    """Evaluate config.settings.base again with these environment values and no .env."""
    monkeypatch.setenv("DJANGO_READ_DOTENV", "0")
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    return runpy.run_path(str(settings.BASE_DIR / "config" / "settings" / "base.py"))


def test_blank_addresses_and_log_level_mean_the_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    base = _base(
        monkeypatch,
        DATABASE_URL="",
        FRONTEND_URL="",
        GITHUB_OAUTH_REDIRECT_URI="",
        LOG_LEVEL="",
        ISSUES_ENTRY_LABELS="",
        THROTTLE_ANON="",
    )
    assert base["DATABASES"]["default"]["NAME"] == "contribfinder"
    assert base["FRONTEND_URL"] == "http://localhost:5173"
    assert base["GITHUB_OAUTH_REDIRECT_URI"].startswith("http://localhost:5173/")
    assert base["LOG_LEVEL"] == "INFO"
    # Blank keeps its meaning here: no labels, and an error of the request limits check.
    assert base["ISSUES_ENTRY_LABELS"] == []
    assert base["REST_FRAMEWORK"]["DEFAULT_THROTTLE_RATES"]["anon"] == ""


def test_log_level_in_any_case(monkeypatch: pytest.MonkeyPatch) -> None:
    assert _base(monkeypatch, LOG_LEVEL="debug")["LOG_LEVEL"] == "DEBUG"
    with pytest.raises(ImproperlyConfigured, match="LOG_LEVEL must be DEBUG, INFO"):
        _base(monkeypatch, LOG_LEVEL="loud")


def test_connecting_to_the_database_has_a_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    address = "postgres://u:p@db.example.com/x"
    options = _base(monkeypatch, DATABASE_URL=address)["DATABASES"]["default"]["OPTIONS"]
    assert options == {"connect_timeout": 5}
    own = _base(monkeypatch, DATABASE_URL=f"{address}?connect_timeout=10")
    assert own["DATABASES"]["default"]["OPTIONS"] == {"connect_timeout": 10}


def test_misspelled_names_are_pointed_out(tmp_path: Path) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text(
        "DISCOVERY_MAX_QUERYS=s3cret\nexport LOGLEVEL=INFO\n# GITHUB_MAX_PAGE=1\n"
        "GITHUB_TOKEN=x\nCOMPOSE_PROJECT_NAME=x\nGITHUB_MAX_PAGES=10\n",
        encoding="utf-8",
    )
    with override_settings(DOTENV_FILE=dotenv):
        messages = misspelled_settings_check()
    assert ids(messages) == ["core.W005", "core.W005"]
    assert "DISCOVERY_MAX_QUERYS" in messages[0].msg and "DISCOVERY_MAX_QUERIES" in messages[0].msg
    assert "LOGLEVEL" in messages[1].msg and "LOG_LEVEL" in messages[1].msg
    assert "s3cret" not in messages[0].msg


def test_no_names_are_compared_without_a_dotenv(tmp_path: Path) -> None:
    assert settings.DOTENV_FILE is None  # the tests read only DATABASE_URL from it
    assert misspelled_settings_check() == []
    with override_settings(DOTENV_FILE=tmp_path / "gone"):
        assert misspelled_settings_check() == []
