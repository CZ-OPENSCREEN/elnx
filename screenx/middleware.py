from django.conf import settings

from django.utils import timezone


class DynamicSessionExpiration:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            # expires = request.session.model.objects.values_list(
            #     "expire_date", flat=True
            # ).get(
            #     session_key=request.session.session_key
            # )
            expires = request.session.expire_date
            if (expires - timezone.now()).total_seconds() < settings.SESSION_COOKIE_AGE * 0.75:
                request.session.set_expiry(
                    settings.SESSION_COOKIE_AGE
                )
        return self.get_response(request)
