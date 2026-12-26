"""Keyword search: start, status and results (spec: keyword-search). Stored data only."""

from typing import Any

from django.db.models import Exists, OuterRef, Prefetch
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import APIException
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.authentication import current_user
from core.serializers import error_responses
from feedback.models import DismissedRepository
from jobs.api import GitHubNotConnectedError, SyncCooldownError
from jobs.serializers import SyncJobSerializer
from services import jobs
from services.repositories.staleness import RELEASED_MARK

from .models import KeywordSearch, KeywordSearchResult
from .serializers import KeywordSearchSerializer, KeywordSearchStartSerializer

NEVER_SEARCHED: dict[str, Any] = {
    "job": None,
    "keyword": None,
    "started_at": None,
    "analyzed_count": 0,
    "left_out_count": 0,
    "unchecked_count": 0,
    "results": [],
}


class ProfileNotAnalyzedError(APIException):
    status_code = 409
    default_code = "not_analyzed"
    default_detail = "Your developer profile is not ready yet. Search once it is."


class SearchRunningError(APIException):
    status_code = 409
    default_code = "search_running"
    default_detail = "A search is already running."


class DiscoveryRunningError(APIException):
    status_code = 409
    default_code = "discovery_running"
    default_detail = "Your profile is being refreshed. Search once that has finished."


class SearchCooldownError(SyncCooldownError):
    default_code = "search_cooldown"
    default_detail = "You searched recently. Try again later."


class KeywordSearchView(APIView):
    """The user's latest keyword search. No score is exposed. The results are one short list,
    never longer than the repositories one search analyzes."""

    @extend_schema(
        operation_id="keyword_search_retrieve",
        responses={200: KeywordSearchSerializer, **error_responses(401)},
    )
    def get(self, request: Request) -> Response:
        user = current_user(request)
        dismissed = DismissedRepository.objects.filter(user=user, repository=OuterRef("repository"))
        visible = (
            KeywordSearchResult.objects.exclude(Exists(dismissed))
            # It gave up its name: until a refresh, its name and link are another project's.
            .exclude(repository__full_name__contains=RELEASED_MARK)
            .select_related("repository")
            .prefetch_related("repository__topics")
        )
        search = (
            KeywordSearch.objects.filter(developer__user=user)
            .select_related("job")
            .prefetch_related(Prefetch("results", queryset=visible))
            .first()
        )
        return Response(KeywordSearchSerializer(search or NEVER_SEARCHED).data)

    @extend_schema(
        operation_id="keyword_search_start",
        request=KeywordSearchStartSerializer,
        responses={202: SyncJobSerializer, **error_responses(400, 401, 403, 409, 429)},
    )
    def post(self, request: Request) -> Response:
        body = KeywordSearchStartSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        try:
            job = jobs.start_keyword_search(current_user(request), body.validated_data["keyword"])
        except jobs.GitHubNotConnected:
            raise GitHubNotConnectedError() from None
        except jobs.ProfileNotAnalyzed:
            raise ProfileNotAnalyzedError() from None
        except jobs.SearchRunning:
            raise SearchRunningError() from None
        except jobs.DiscoveryRunning:
            raise DiscoveryRunningError() from None
        except jobs.SyncCooldown as cooldown:
            raise SearchCooldownError(cooldown.retry_after) from None
        return Response(SyncJobSerializer(job).data, status=202)
