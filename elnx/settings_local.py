from .settings import *

DATABASES = {
    'default': {
        'NAME': 'elnx',
        'ENGINE': 'django.db.backends.postgresql_psycopg2',
        'ATOMIC_REQUESTS': True,
    },
}