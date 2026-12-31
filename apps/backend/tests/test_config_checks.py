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
    STATED_PERIODS,
    encrypted_redis_check,
    example_values_check,
    github_oauth_check,
    oauth_scopes_check,
    request_limits_check,
    stated_periods_check,
    sync_github_config_check,
)
from core.startup import run_startup_checks

from .checks_helpers import ids, use_production_values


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


# --- Scopes and stated periods (change settings-match-promises) ---------------------------


@pytest.mark.parametrize("scopes", [[], ["read:user"], ["read:user", "user:email"]])
def test_scopes_for_public_profile_data(scopes: list[str]) -> None:
    with override_settings(GITHUB_OAUTH_SCOPES=scopes):
        assert oauth_scopes_check() == []


def test_other_scopes_are_refused() -> None:
    with override_settings(GITHUB_OAUTH_SCOPES=["read:user", "public_repo"]):
        messages = oauth_scopes_check()
    assert ids(messages) == ["core.E062"]
    assert messages[0].msg == (
        "GITHUB_OAUTH_SCOPES must not contain public_repo; allowed: read:user, user:email."
    )


def test_production_startup_refuses_a_scope_for_private_code(settings) -> None:
    use_production_values(settings)
    settings.GITHUB_OAUTH_SCOPES = ["repo"]
    with pytest.raises(SystemCheckError, match=r"must not contain repo"):
        run_startup_checks()


def test_default_periods_match_the_privacy_page() -> None:
    assert stated_periods_check() == []


@pytest.mark.parametrize("name", STATED_PERIODS)
def test_a_changed_period_warns(name: str) -> None:
    with override_settings(**{name: 30}):
        messages = stated_periods_check()
    assert ids(messages) == ["core.W006"]
    assert messages[0].msg.startswith(name)


# --- Values production refuses (change production-start-safeguards) ------------------------


def test_production_values_pass(settings) -> None:
    use_production_values(settings)
    assert example_values_check() == []


def test_local_values_are_fine_outside_production(settings) -> None:
    settings.SECRET_KEY = "change-me"
    settings.GITHUB_CLIENT_ID = ""
    settings.FRONTEND_URL = "http://localhost:5173"
    assert example_values_check() == []
    assert ids(github_oauth_check()) == ["core.W001"]


def test_example_values_are_refused_all_at_once(settings) -> None:
    use_production_values(settings)
    settings.SECRET_KEY = "change-me"
    settings.GITHUB_CLIENT_SECRET = ""
    settings.FRONTEND_URL = "http://localhost:5173"
    settings.GITHUB_OAUTH_REDIRECT_URI = "http://localhost:5173/api/v1/auth/github/callback"
    messages = [*github_oauth_check(), *example_values_check()]
    assert ids(messages) == ["core.E064", "core.E063", "core.E065", "core.E065"]
    assert "change-me" not in str(messages)


@pytest.mark.parametrize(
    "address",
    [
        "",
        "example.com",
        "http://app.example.com",
        "https://",
        "https://localhost",
        "https://app.localhost:8443",
        "https://127.0.0.1",
        "https://127.0.0.2:8443",
        "https://[::1]",
        "https://0.0.0.0",
        "https://[broken",
    ],
)
def test_frontend_addresses_production_refuses(settings, address: str) -> None:
    use_production_values(settings)
    settings.FRONTEND_URL = address
    messages = example_values_check()
    assert ids(messages) == ["core.E065"]
    assert "FRONTEND_URL" in messages[0].msg


@pytest.mark.parametrize(
    "address",
    [
        "",
        "redis://localhost:6379/1",
        "rediss://r.example.com:6380/0?ssl_cert_reqs=required",
        "rediss://r.example.com:6380/0?ssl_ca_certs=/ca.pem&ssl_cert_reqs=required",
    ],
)
def test_accepted_redis_addresses(address: str) -> None:
    with override_settings(REDIS_URL=address):
        assert encrypted_redis_check() == []


@pytest.mark.parametrize(
    "query", ["", "?ssl_cert_reqs=none", "?ssl_cert_reqs=optional", "?ssl_cert_reqs=CERT_REQUIRED"]
)
def test_encrypted_redis_must_check_the_certificate(query: str) -> None:
    with override_settings(REDIS_URL=f"rediss://:s3cret@r.example.com:6380/0{query}"):
        messages = encrypted_redis_check()
    assert ids(messages) == ["core.E066"]
    assert "s3cret" not in messages[0].msg and "example.com" not in messages[0].msg
