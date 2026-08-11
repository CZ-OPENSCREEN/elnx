import logging
from django.http import HttpResponse, HttpRequest, HttpResponseBadRequest
from django.core.exceptions import BadRequest
from django.conf import settings

from django.utils import timezone


logger = logging.getLogger(__name__)

class DynamicSessionExpiration:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and not request.GET.get("session_expiry_check"):
            expires = getattr(request.session, "expire_date", None)
            if(
                expires
                and (expires - timezone.now()).total_seconds() < settings.SESSION_COOKIE_AGE * 0.75
            ):
                request.session.set_expiry(
                    settings.SESSION_COOKIE_AGE
                )
        return self.get_response(request)


class ProcessExceptionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request: HttpRequest, exception: BaseException) -> HttpResponse | None:
        match exception:
            case BadRequest():
                logger.info("Returning HTTP 400 from BadRequest exception: %r at %s %r", exception, request.method, request.path)
                return HttpResponseBadRequest(str(exception), content_type="text/plain")
        return None
