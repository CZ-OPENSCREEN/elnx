import secrets
import sys
from screenx.settings import *
from screenx.settings_ontology import *


# assert False

DATABASES = {
    'default': {
        'NAME': 'screenx',
        'ENGINE': 'screenx.db.backends.postgresql',
        'USER': 'postgres',
        'PASSWORD': os.environ["PGPASSWORD"],
        'HOST': 'host.containers.internal',
        'PORT': '5432',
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

INSTALLED_APPS = [ *INSTALLED_APPS,
                   'sxhelpdesk',
                   'sxczos',
                   'sxinventory',
                   'sxcellario',
                   # 'sxwebauthn'
                  ]

