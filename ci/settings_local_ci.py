import sys
from screenx.settings import *
from screenx.settings_ontology import *


# assert False

DATABASES = {
    'default': {
        'NAME': 'screenx',
        'ENGINE': 'django.db.backends.postgresql_psycopg2',
        'USER': 'postgres',
        'PASSWORD': os.environ["PGPASSWORD"],
        'HOST': 'host.containers.internal',
        'PORT': '5432',
        'TEST': {
            'NAME': 'screenx_test',
        },
        'ATOMIC_REQUESTS': True,
    },
}

NOTIFICATIONS_FORCE_EMAIL = True
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
INSTANCE_LABEL = "dev"

SUPPORT_URL = "/helpdesk"

INSTALLED_APPS = [ *INSTALLED_APPS,
                   'sxhelpdesk',
                   'sxczos',
                   'sxinventory',
                   'sxcellario',
                   # 'sxwebauthn'
                  ]

