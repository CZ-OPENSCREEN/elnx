# This will make sure the app is always imported when
# Django starts so that shared_task will use this app.

from django.conf import settings


if getattr(settings, "CELERY_AUTOIMPORT", False):
    print("yo")
    from .celery import app as celery_app

    __all__ = ('celery_app',)
