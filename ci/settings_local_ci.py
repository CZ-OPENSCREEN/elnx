import secrets
import sys
import os
from screenx.settings import *
from screenx.settings_ontology import *


# assert False

DATABASES = {
    'default': {
        'NAME': os.environ.get("PGDATABASE", 'screenx_ci'),
        'ENGINE': 'screenx.db.backends.postgresql',
        'USER': os.environ.get("PGUSER", 'postgres'),
        'PASSWORD': os.environ["PGPASSWORD"],
        'HOST': os.environ.get("PGHOST", 'host.containers.internal'),
        'PORT': os.environ.get("PGPORT", '5432'),
        'CREATE_EXTENSIONS': [
            'rdkit',
            'unaccent',
        ],
        'TEST': {
            'CREATE_EXTENSIONS': [ 'unaccent', 'rdkit' ],
            'NAME': 'screenx_test',
        },
        'ATOMIC_REQUESTS': True,
    },
}

LOGIN_EMAIL = True # allow this so we can test it

NOTIFICATIONS_FORCE_EMAIL = True
ABSENCE_NOTIFICATION_MOCK = True
EVENTS_CALENDAR_REMINDER_MOCK = True
EMAIL_BACKEND = 'ci.test_email_backend.EmailBackend'
INSTANCE_LABEL = "dev"

SUPPORT_URL = "/helpdesk"

SECRET_KEY = secrets.token_urlsafe(30)
# IT blocks requests to api.haveibeenpwned.com ...
PWNED_PASSWORDS_MOCK = True

INSTALLED_APPS = [ *INSTALLED_APPS,
                   'sxhelpdesk',
                   'sxczos',
                   'sximpulse',
                   'sxinventory',
                   'sxcellario',
                   # 'sxwebauthn'
                  ]

ALLOWED_HOSTS = ("localhost", "127.0.0.1", "::1")

PASSWORD_HASHERS = [
    "screenx.auth_backends.ScreenXTestOnlyPasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]

TOTP_ANTI_REPLAY_MOCK = True
