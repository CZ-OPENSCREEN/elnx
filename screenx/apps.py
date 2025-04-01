# import os
from django.conf import settings
from django.utils.module_loading import autodiscover_modules
from django.apps import AppConfig


class ScreenxConfig(AppConfig):
    name = 'screenx'
    verbose_name = "Screenx base app"

    def ready(self):
        autodiscover_modules("imports")
        autodiscover_modules("reformats")
        autodiscover_modules("navigation")

        settings.CELERY_BEAT_SCHEDULE["events_check_reminders"] = {
            "task": "screenx.tasks.refresh_cryobase_tokens",
            "schedule": settings.CRYOBASE_REFRESH_PERIOD,
        }
