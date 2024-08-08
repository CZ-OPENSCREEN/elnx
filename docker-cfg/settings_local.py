import os

from .settings import *

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DATABASE_NAME'),
        'USER': os.environ.get('DATABASE_USER'),
        'PASSWORD': os.environ.get('DATABASE_PASSWORD'),
        'HOST': os.environ.get('DATABASE_HOST'), # For local development, use 'localhost' or '127.0.0.1'
        'PORT': os.environ.get('DATABASE_PORT'),
        'ATOMIC_REQUESTS': True,
    },
}
MEDIA_ROOT = "/opt/media"


# EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
# # ROOT_URLCONF = "screenx.urls_local"
# X_FRAME_OPTIONS = 'SAMEORIGIN'

# DATA_UPLOAD_MAX_MEMORY_SIZE = 100 * 1024**2

# SESSION_COOKIE_SECURE = False
# CSRF_COOKIE_SECURE = False
# SESSION_COOKIE_AGE = 24 * 60 * 60
# INSTANCE_LABEL = "LOC"
# TWOFA_DISABLED = True


# ABSENCE_SLACK_TOKEN = "***REMOVED***"
# ABSENCE_SLACK_CHANNEL = "bot_test"
# LOGIN_EMAIL = True

# ABSENCE_FILTER_USERGROUP = True
