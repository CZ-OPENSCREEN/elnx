# pyrefly: ignore-errors[bad-assignment]

"""
Django settings for ELNX

For more information on this file, see
https://docs.djangoproject.com/en/3.1/topics/settings/

For the full list of settings and their values, see
https://docs.djangoproject.com/en/3.1/ref/settings/
"""

# ruff: file-ignore[F403, F405]

import os

from screenx.settings import *

# Application definition

INSTALLED_APPS = [
    'screenx',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.postgres',
    'django_vite',
    'drf_spectacular',
    'drf_spectacular_sidecar',
    "sxbooking",
    # "sxnotebook",
    "elnx.notebook_app.NotebookApp",
    'taggit',
    'sxmetadata.apps.SxmetadataConfig',
    "elnx",
    'screenx.absence',
    'screenx.people_booking',
    'screenx.room_booking',
    'ontology.apps.OntologyConfigURLs',
    'rest_framework',
    'django_filters',
    'ModelTracker',
    'screenx.event_calendar',
]

INSTALLED_APPS.extend([a for a in os.environ.get("EXTRA_APPS", "").split(" ") if a])

# TODO: missing DynamicSessionExpiration + ModelTrackerMiddleware?
# MIDDLEWARE = [
# ]

# Database
# https://docs.djangoproject.com/en/3.1/ref/settings/#databases

DATABASES['default']['NAME'] = os.environ.get('DATABASE_NAME', 'elnx')
DATABASES['default']['USER'] = os.environ.get('DATABASE_USER', 'elnx')

# TODO: what is this
DATA_ROOT = os.path.join(BASE_DIR, "elnx/data")

TIME_ZONE = 'UTC'

DATA_UPLOAD_MAX_MEMORY_SIZE = 25 * 1024**2

# TODO: this should maybe be different?
# HTML_HEAD = [
# ]

ROOT_URLCONF = "elnx.urls"

SITE_TITLE = "ELNX"

PEOPLE_BOOKING_FILTER_USERGROUP = True
ABSENCE_FILTER_USERGROUP = True
BOOKING_CALENDARS = [
    ('absence:absence', 'Absence'),
    ('people-booking', 'People'),
    ('room-booking', 'Rooms'),
    ('device-booking', 'Devices'),
    ('event-calendar:events', 'Events'),
]

PROJECT_DEFAULTS = {
    "status": {"name": "New"},
}


def proj_roles(req):
    return [{
        "user": req.user, "role": "researcher",
    }]


PROJECT_ROLES_DEFAULT = proj_roles
NAVIGATION = "elnx.navigation.NAVIGATION"

VUE_BUILD_DIR = "elnx/static/vue"

LOGIN_LABEL = "ELNX login"
LOGIN_SUBLABEL = None
LOGIN_PASSWORD_RESET = True

SPECTACULAR_SETTINGS["TITLE"] = "ELNX API"
