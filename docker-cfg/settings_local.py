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

ALLOWED_HOSTS = [h for h in os.environ.get('ALLOWED_HOSTS', "").split(" ") if h]

if bool(int(os.environ.get("DJANGO_BEHIND_PROXY") or "0")):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

SECRET_KEY = os.environ.get('SECRET_KEY')

INSTALLED_APPS.extend([a for a in os.environ.get("EXTRA_APPS", "").split(" ") if a])

CELERY_BROKER_URL = os.environ.get('BROKER_URL')
CELERY_RESULT_BACKEND = os.environ.get('RESULT_BACKEND')
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_BEAT_SCHEDULE = {}
CELERY_BEAT_SCHEDULE_FILENAME = "/opt/tmp/celerybeat-schedule"
