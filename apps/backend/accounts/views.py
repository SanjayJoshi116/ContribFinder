import logging
import re
import secrets
import time
from datetime import timedelta
from typing import TypedDict
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import login, logout, update_session_auth_hash
from django.http import HttpResponseRedirect
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework.exceptions import APIException
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.authentication import current_user
from core.serializers import error_responses
from services import accounts, audit, jobs
from services.github import oauth
from services.github.accounts import AccountInactive, link_github_account, refuse_token

from .models import AuditEvent, User
from .serializers import DisconnectResultSerializer, MeSerializer

logger = logging.getLogger(__name__)

# Pending sign-ins, {state: PendingSignIn}: one per tab that started sign-in (several may be
# open), each single-use and short-lived.
OAUTH_STATES_SESSION_KEY = "github_oauth_states"


class PendingSignIn(TypedDict):
    issued: float
    verifier: str  # PKCE: only the code exchange sends it
    next: str  # path of the app to return to, "" for the normal page


# A signed-in page of the app. The same rule as `keptPath` in the SPA (returnPath.ts).
_APP_PATH = re.compile(r"/app(?:[/?][^\x00-\x1f\x7f-\x9f\\]*)?")
# "." and ".." segments, which a browser resolves: /app/../api is not a page of the app.
_DOT_SEGMENT = re.compile(r"/(?:\.|%2e){1,2}(?:/|$)", re.IGNORECASE)
_MAX_APP_PATH = 500


def _app_path(value: str) -> str:
    """``value`` if it is a signed-in page of the app, else "" (ignored, not an error)."""
    if len(value) > _MAX_APP_PATH or not _APP_PATH.fullmatch(value):
        return ""
    return "" if _DOT_SEGMENT.search(re.split(r"[?#]", value)[0]) else value


# Error codes the frontend understands (?auth_error=<code>).
ERROR_CANCELLED = "cancelled"
ERROR_INVALID_STATE = "invalid_state"
ERROR_FAILED = "failed"  # retryable

_REDIRECT_RESPONSE = OpenApiResponse(description="Redirect (302).")


def _frontend_redirect(path: str, **params: str) -> HttpResponseRedirect:
    query = f"?{urlencode(params)}" if params else ""
    return HttpResponseRedirect(f"{settings.FRONTEND_URL}{path}{query}")


def _auth_error(
    request: Request, code: str, reason: str, next_path: str = ""
) -> HttpResponseRedirect:
    """Back to the sign-in page, which offers the same return path again."""
    audit.record(
        AuditEvent.Action.SIGN_IN_FAILED,
        AuditEvent.Outcome.FAILURE,
        request=request,
        metadata={"reason": reason, "error_code": code},
    )
    kept = {"next": next_path} if next_path else {}
    return _frontend_redirect(settings.FRONTEND_AUTH_ERROR_PATH, auth_error=code, **kept)


def _pending_states(request: Request) -> dict[str, PendingSignIn]:
    """Unexpired pending sign-ins of this session, oldest first. An entry in the old shape (a
    bare time) counts as expired."""
    oldest = time.time() - settings.OAUTH_STATE_TTL_SECONDS
    stored: dict[str, PendingSignIn] = request.session.get(OAUTH_STATES_SESSION_KEY, {})
    return {
        state: pending
        for state, pending in stored.items()
        if isinstance(pending, dict) and pending["issued"] > oldest
    }


class GitHubLoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    @extend_schema(
        operation_id="auth_github_start",
        parameters=[
            OpenApiParameter(
                "next",
                str,
                required=False,
                description="Signed-in page of the app to return to. Any other value is ignored.",
            ),
        ],
        responses={302: _REDIRECT_RESPONSE, **error_responses(429)},
        auth=[],
    )
    def get(self, request: Request) -> HttpResponseRedirect:
        state = secrets.token_urlsafe(32)
        states = _pending_states(request)
        verifier = secrets.token_urlsafe(32)
        states[state] = {
            "issued": time.time(),
            "verifier": verifier,
            "next": _app_path(request.query_params.get("next", "")),
        }
        newest = list(states.items())[-settings.OAUTH_STATE_MAX_PENDING :]
        request.session[OAUTH_STATES_SESSION_KEY] = dict(newest)
        return HttpResponseRedirect(oauth.build_authorize_url(state, verifier))


class GitHubCallbackView(APIView):
    # Not throttled: it needs a single-use state that only the throttled start view issues, and
    # a 429 here would show as a raw JSON page on the browser's navigation.
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        operation_id="auth_github_callback",
        parameters=[
            OpenApiParameter("code", str, required=False),
            OpenApiParameter("state", str, required=False),
            OpenApiParameter("error", str, required=False),
        ],
        responses={302: _REDIRECT_RESPONSE, **error_responses(429)},
        auth=[],
    )
    def get(self, request: Request) -> HttpResponseRedirect:
        # Single use: a matching state is consumed whatever happens next; other tabs' states stay.
        # A dict lookup is fine here: states are 256-bit random values, timing reveals nothing.
        states = _pending_states(request)
        matched = states.pop(request.query_params.get("state", ""), None)
        if OAUTH_STATES_SESSION_KEY in request.session:  # no session row for stray callbacks
            request.session[OAUTH_STATES_SESSION_KEY] = states

        if matched is None:
            return _auth_error(request, ERROR_INVALID_STATE, "state_mismatch")

        next_path = matched["next"]

        if error := request.query_params.get("error"):
            if error == "access_denied":
                return _auth_error(request, ERROR_CANCELLED, "access_denied", next_path)
            return _auth_error(request, ERROR_FAILED, "authorization_error", next_path)

        code = request.query_params.get("code")
        if not code:
            return _auth_error(request, ERROR_FAILED, "missing_code", next_path)

        token = None
        try:
            token = oauth.exchange_code(code, matched["verifier"])
            identity = oauth.fetch_identity(token.access_token)
        except oauth.OAuthError as exc:
            logger.warning("GitHub sign-in failed: %s", exc.code)
            if token is not None:
                refuse_token(token.access_token, grant=False)
            return _auth_error(request, ERROR_FAILED, exc.code, next_path)

        try:
            result = link_github_account(identity, token)
            login(request, result.user, backend="django.contrib.auth.backends.ModelBackend")
            # A fixed end: saving the session later (another sign-in started, other devices
            # signed out) must not extend it past what ``freshness.due_profiles`` assumes.
            request.session.set_expiry(
                timezone.now() + timedelta(seconds=settings.SESSION_COOKIE_AGE)
            )
        except AccountInactive:
            refuse_token(token.access_token, grant=True)
            return _auth_error(request, ERROR_FAILED, "account_inactive", next_path)
        except Exception as exc:
            # A page the browser navigated to: redirect, never a JSON 500. Type only (no token).
            logger.warning("GitHub sign-in failed while linking: %s", type(exc).__name__)
            refuse_token(token.access_token, identity.github_id, grant=False)
            return _auth_error(request, ERROR_FAILED, "internal_error", next_path)
        audit.record(
            AuditEvent.Action.SIGN_IN,
            AuditEvent.Outcome.SUCCESS,
            user=result.user,
            request=request,
            metadata={
                "github_id": identity.github_id,
                "github_username": identity.login,
                "created_user": result.created_user,
            },
        )
        accounts.start_work_after_sign_in(result.user)
        if next_path and jobs.last_completed(result.user):
            return _frontend_redirect(next_path)
        return _frontend_redirect(settings.FRONTEND_SIGNED_IN_PATH)  # leads to onboarding


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        operation_id="auth_csrf",
        responses={204: OpenApiResponse(description="CSRF cookie set.")},
        auth=[],
    )
    def get(self, request: Request) -> Response:
        return Response(status=204)


class MeView(APIView):
    @extend_schema(operation_id="auth_me", responses={200: MeSerializer, **error_responses(401)})
    def get(self, request: Request) -> Response:
        user = User.objects.select_related("github_account").get(pk=current_user(request).pk)
        return Response(MeSerializer(user).data)


class LogoutView(APIView):
    @extend_schema(
        operation_id="auth_logout",
        request=None,
        responses={204: OpenApiResponse(description="Signed out."), **error_responses(401, 403)},
    )
    def post(self, request: Request) -> Response:
        user = request.user
        audit.record(
            AuditEvent.Action.LOGOUT,
            AuditEvent.Outcome.SUCCESS,
            user=user if isinstance(user, User) else None,
            request=request,
        )
        logout(request)
        return Response(status=204)


class PasswordAccountError(APIException):
    status_code = 409
    default_code = "password_account"
    default_detail = "This account signs in with a password. Change it to end other sessions."


class LogoutOthersView(APIView):
    @extend_schema(
        operation_id="auth_logout_others",
        request=None,
        responses={
            204: OpenApiResponse(description="Every other session ended."),
            **error_responses(401, 403, 409),
        },
    )
    def post(self, request: Request) -> Response:
        user = current_user(request)
        try:
            accounts.end_other_sessions(user, request)
        except accounts.HasPassword:
            raise PasswordAccountError() from None
        update_session_auth_hash(request, user)
        return Response(status=204)


class GitHubDisconnectView(APIView):
    @extend_schema(
        operation_id="auth_github_disconnect",
        request=None,
        responses={200: DisconnectResultSerializer, **error_responses(401, 403)},
    )
    def post(self, request: Request) -> Response:
        revocation = accounts.disconnect_github(current_user(request), request)
        logout(request)
        return Response(DisconnectResultSerializer({"revocation": revocation}).data)


class AccountView(APIView):
    @extend_schema(
        operation_id="auth_account_delete",
        responses={
            204: OpenApiResponse(description="Account and data deleted; signed out."),
            **error_responses(401, 403),
        },
    )
    def delete(self, request: Request) -> Response:
        accounts.delete_account(current_user(request), request)
        logout(request)
        return Response(status=204)
