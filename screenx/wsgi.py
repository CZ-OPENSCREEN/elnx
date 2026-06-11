"""
WSGI config for screenx project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/3.1/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'screenx.settings')

from django.conf import settings

if not settings.DEBUG:
    if len(settings.SECRET_KEY) < 24:
        raise Exception(f"SECRET_KEY is too short (must be at least 24 chars): {settings.SECRET_KEY[:15]}")
    if "txil5j)n9-+$5nn6" in settings.SECRET_KEY:
        raise Exception(f"SECRET_KEY is not secret - it's the old default key: {settings.SECRET_KEY[:15]}")

application = get_wsgi_application()
