import os

from .settings import *  # noqa

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DATABASE_NAME'),
        'USER': os.environ.get('DATABASE_USER'),
        'PASSWORD': os.environ.get('DATABASE_PASSWORD'),
        'HOST': os.environ.get('DATABASE_HOST'),
        'PORT': os.environ.get('DATABASE_PORT'),
        # 'ATOMIC_REQUESTS': True,
    },
}

MEDIA_ROOT = "/opt/media"

DEBUG = bool(int(os.environ.get("DJANGO_DEBUG") or "0"))

if bool(int(os.environ.get("DJANGO_BEHIND_PROXY") or "0")):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

CELERY_BEAT_SCHEDULE_FILENAME = os.environ.get("TMPDIR", "/tmp") + "celerybeat-schedule"
