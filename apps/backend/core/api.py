from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .health import HEALTHY, OK, check_background_work, run_checks
from .serializers import HealthSerializer


class HealthView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    # Infrastructure probes poll at any rate from one address; the checks are two pings.
    throttle_classes = []

    @extend_schema(
        operation_id="health",
        responses={200: HealthSerializer, 503: HealthSerializer},
        auth=[],
    )
    def get(self, request: Request) -> Response:
        checks = run_checks()
        healthy = all(value in HEALTHY for value in checks.values())
        return Response(
            {
                "status": "ok" if healthy else "degraded",
                "checks": checks,
                "background_work": check_background_work(checks["redis"]),
            },
            # The app answers without Redis: only the database takes a web server out of service.
            status=200 if checks["database"] == OK else 503,
        )
