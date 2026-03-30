import secrets
import sys
import os
from screenx.settings import *
from screenx.settings_ontology import *


# assert False

DATABASES = {
    'default': {
        'NAME': 'screenx_ci',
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

NOTIFICATIONS_FORCE_EMAIL = True
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
INSTANCE_LABEL = "dev"

SUPPORT_URL = "/helpdesk"

SECRET_KEY = secrets.token_urlsafe(30)
# IT blocks requests to api.haveibeenpwned.com ...
PWNED_PASSWORDS_MOCK = True

INSTALLED_APPS = [ *INSTALLED_APPS,
                   'sxhelpdesk',
                   'sxczos',
                   'sxinventory',
                   'sxcellario',
                   # 'sxwebauthn'
                  ]

