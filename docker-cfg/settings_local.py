import os

from .settings import *  # noqa

MEDIA_ROOT = "/opt/media"

DEBUG = bool(int(os.environ.get("DJANGO_DEBUG") or "0"))

if bool(int(os.environ.get("DJANGO_BEHIND_PROXY") or "0")):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

CELERY_BEAT_SCHEDULE_FILENAME = os.path.join(os.environ.get("TMPDIR", "/tmp/"), "celerybeat-schedule")
