import logging
import threading
from typing import TYPE_CHECKING

from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import BadRequest
from django.http import HttpRequest, HttpResponse, HttpResponseBadRequest
from django.utils import timezone
from rest_framework.exceptions import NotAuthenticated

if TYPE_CHECKING:
    from screenx.models import User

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


_thread_locals = threading.local()

DEFAULT_USER = AnonymousUser()


def get_current_request() -> HttpRequest | None:
    """ returns the request object for this thread """
    return getattr(_thread_locals, "request", None)

def get_current_user() -> AnonymousUser | "User":
    """ returns the current user, if exist, otherwise returns DEFAULT_USER """
    if (user := getattr(_thread_locals, "user", None)):
        return user
    if (request := get_current_request()):
        return request.user  # type: ignore
    return DEFAULT_USER

def get_current_user_or_401() -> "User":
    user = get_current_user()
    if user.is_authenticated:
        return user  # type: ignore
    raise NotAuthenticated()

def set_current_user(user: "User" | None):
    _thread_locals.user = user

def set_current_request(request: HttpRequest | None):
    _thread_locals.user = None
    _thread_locals.request = request


def thread_local_middleware(get_response):
    def middleware(request):
        try:
            set_current_request(request)
            return get_response(request)
        finally:
            set_current_request(None)
    return middleware
