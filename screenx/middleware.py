from django.conf import settings

from django.utils import timezone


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
