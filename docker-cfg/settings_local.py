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
        'ATOMIC_REQUESTS': True,
    },
}
MEDIA_ROOT = "/opt/media"

DEBUG = bool(int(os.environ.get("DJANGO_DEBUG", "0")))

ALLOWED_HOSTS = [h for h in os.environ.get('ALLOWED_HOSTS').split(" ") if h]
CSRF_TRUSTED_ORIGINS = [c for c in os.environ.get('CSRF_TRUSTED_ORIGINS').split(" ") if c]

SECRET_KEY = os.environ.get('SECRET_KEY')
