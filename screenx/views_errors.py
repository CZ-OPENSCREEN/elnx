# from collections import defaultdict
import sys

from django.conf import settings
from django.http import HttpRequest, HttpResponse, Http404
from django.views.debug import technical_404_response, technical_500_response

import logging
logger = logging.getLogger("screenx.views_errors")

def handler500(request: HttpRequest) -> HttpResponse:
    if settings.ALLOW_ADMIN_DEBUG_ERRORS and\
            request.user.is_superuser == True:  # noqa: E712 (fail closed if it's method or something)
        try:
            request.accepts = lambda media_type: True # return HTML page
            return technical_500_response(request, *sys.exc_info())
        except Exception:
            logger.exception("Error page failed...")
            return HttpResponse("There was exception, but error page also failed. See logs", status=500)


    return HttpResponse(status=500)

def handler404(request: HttpRequest, exception: Http404) -> HttpResponse:
    if settings.ALLOW_ADMIN_DEBUG_ERRORS and\
            request.user.is_staff == True:  # noqa: E712 (fail closed)
        # this only lists available URLs, which is not particularly secret
        # although better to keep it away from scrapers
        #  -> require staff users
        return technical_404_response(request, exception)

    return HttpResponse(status=404)
