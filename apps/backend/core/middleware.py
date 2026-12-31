from django.http import HttpRequest
from django.http.response import HttpResponsePermanentRedirect
from django.middleware import common

HEALTH_PATH = "/api/v1/health/"


class CommonMiddleware(common.CommonMiddleware):
    """Django's, without its host check for the health address: load balancers call a server by
    its IP address. That answer holds no address and no personal data."""

    def process_request(self, request: HttpRequest) -> HttpResponsePermanentRedirect | None:
        if request.path_info == HEALTH_PATH:
            return None
        return super().process_request(request)
