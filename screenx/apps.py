# import os
from django.conf import settings
from django.utils.module_loading import autodiscover_modules, import_string
from django.urls import include, path
from django.apps import AppConfig


class ScreenxConfig(AppConfig):
    name = 'screenx'
    verbose_name = "Screenx base app"
    default = True

    def ready(self):
        from django.contrib.auth.models import Group
        from .models import AutocompleteConfig

        Group.autocomplete_config = AutocompleteConfig(
            ["pk", "name"],
            perms=("auth.view_group", )
        )

        autodiscover_modules("imports")
        autodiscover_modules("reformats")
        autodiscover_modules("navigation")

        settings.CELERY_BEAT_SCHEDULE["events_check_reminders"] = {
            "task": "screenx.tasks.refresh_cryobase_tokens",
            "schedule": settings.CRYOBASE_REFRESH_PERIOD,
        }


class ScreenxURLsAutohook(AppConfig):
    # name = "screenx"
    prefix = ""
    autohook_urls = True
    secure_urls = True

    @property
    def root_urlconf(self):
        return import_string(f"{settings.ROOT_URLCONF}.urlpatterns")

    def hook_urls(self):
        from django_utils.urls import path as ppath
        # urlpatterns = import_string(f"{settings.ROOT_URLCONF}.urlpatterns")
        p = ppath if self.secure_urls else path
        self.root_urlconf.append(p(self.prefix, include(f"{self.name}.urls")))

    def ready(self):
        if self.autohook_urls:
            self.hook_urls()
