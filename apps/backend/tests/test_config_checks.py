"""Startup checks for job, sync and GitHub settings (change dev-scripts-checks)."""

import ast
import re
from pathlib import Path

import pytest
from django.conf import settings as django_settings
from django.core.management.base import SystemCheckError
from django.test import override_settings

from core.checks import (
    NON_NEGATIVE_INT_SETTINGS,
    POSITIVE_INT_SETTINGS,
    POSITIVE_NUMBER_SETTINGS,
    request_limits_check,
    sync_github_config_check,
)
from core.startup import run_startup_checks

from .checks_helpers import ids


def test_defaults_pass() -> None:
    assert sync_github_config_check() == []


@pytest.mark.parametrize("name", POSITIVE_INT_SETTINGS)
@pytest.mark.parametrize("value", [0, -1, "5", 1.5, True])
def test_positive_integers(name: str, value: object) -> None:
    with override_settings(**{name: value}):
        assert ids(sync_github_config_check()) == ["core.E020"]


@pytest.mark.parametrize("name", NON_NEGATIVE_INT_SETTINGS)
def test_non_negative_integers(name: str) -> None:
    with override_settings(**{name: 0}):
        assert sync_github_config_check() == []
    with override_settings(**{name: -1}):
        assert ids(sync_github_config_check()) == ["core.E050"]


@pytest.mark.parametrize("name", POSITIVE_NUMBER_SETTINGS)
@pytest.mark.parametrize("value", [0, -2.5, "10", None])
def test_positive_numbers(name: str, value: object) -> None:
    with override_settings(**{name: value}):
        assert ids(sync_github_config_check()) == ["core.E051"]


def test_positive_number_accepts_int() -> None:
    with override_settings(GITHUB_HTTP_TIMEOUT=3):
        assert sync_github_config_check() == []


def test_production_startup_refuses_zero_recovery_interval(settings) -> None:
    settings.RUN_STARTUP_CHECKS = True
    settings.JOB_RECOVERY_INTERVAL_SECONDS = 0
    with pytest.raises(SystemCheckError, match="JOB_RECOVERY_INTERVAL_SECONDS"):
        run_startup_checks()


# --- Request limits, and every setting has a check (startup-checks-limits-and-schema) -------


def _limits(scope: str, rate: object) -> dict[str, object]:
    framework = django_settings.REST_FRAMEWORK
    rates = {**framework["DEFAULT_THROTTLE_RATES"], scope: rate}
    return {**framework, "DEFAULT_THROTTLE_RATES": rates}


def test_default_request_limits_pass() -> None:
    assert request_limits_check() == []


@pytest.mark.parametrize("rate", ["1/s", "60/min", "300/minute", "5/hour", "1000/day"])
def test_request_limits_drf_reads(rate: str) -> None:
    with override_settings(REST_FRAMEWORK=_limits("anon", rate)):
        assert request_limits_check() == []


@pytest.mark.parametrize("scope", ["anon", "user", "auth"])
@pytest.mark.parametrize(
    "rate", ["60 per minute", "60", "0/min", "-5/min", "", "1.5/min", "60/", "60/week", None]
)
def test_wrong_request_limits(scope: str, rate: object) -> None:
    with override_settings(REST_FRAMEWORK=_limits(scope, rate)):
        messages = request_limits_check()
    assert ids(messages) == ["core.E061"]
    assert f"THROTTLE_{scope.upper()}" in str(messages[0])


def test_production_startup_refuses_a_wrong_request_limit(settings) -> None:
    settings.RUN_STARTUP_CHECKS = True
    settings.REST_FRAMEWORK = _limits("anon", "60 per minute")
    with pytest.raises(SystemCheckError, match="THROTTLE_ANON"):
        run_startup_checks()


def _checkable_settings(source: str) -> set[str]:
    """Names assigned from a call that reads a number or a structure from the environment."""
    names = set()
    for node in ast.parse(source).body:
        if not isinstance(node, ast.Assign | ast.AnnAssign) or node.value is None:
            continue
        calls = {ast.unparse(n.func) for n in ast.walk(node.value) if isinstance(n, ast.Call)}
        if calls & {"env.int", "env.float", "env_mapping", "env_json"}:
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            names |= {target.id for target in targets if isinstance(target, ast.Name)}
    return names


def test_every_numeric_or_structured_setting_has_a_check() -> None:
    backend = Path(__file__).resolve().parents[1]
    names = _checkable_settings((backend / "config/settings/base.py").read_text(encoding="utf-8"))
    assert "SYNC_MAX_ATTEMPTS" in names, "no settings found: the detection is broken"
    checked = (backend / "core/checks.py").read_text(encoding="utf-8")
    assert sorted(n for n in names if not re.search(rf"\b{n}\b", checked)) == []
