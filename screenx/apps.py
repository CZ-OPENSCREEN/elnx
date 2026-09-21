import os
from . import utils_static, utils
from django.conf import settings
from django.utils.module_loading import autodiscover_modules, import_string
from django.urls import include, path
from django.apps import AppConfig



def link_static_hook():
    ku = getattr(settings, "KETCHER_URL", None)

    def copy_map(d):
        return [
            (utils.join_path("standalone", f), "")
            for f in os.listdir(utils.join_path(d, "standalone"))
        ]

    if ku:
        utils_static.get_static_project(
            "ketcher", ku, "ketcher", copy_map
        )

class ScreenxConfig(AppConfig):
    name = 'screenx'
    verbose_name = "Screenx base app"
    default = True

    def ready(self):
        from django.contrib.auth.models import Group
        from .models import AutocompleteConfig

        if settings.DEBUG:
            # only allow localhost, .local, .lan in ALLOWED_HOSTS
            # by default Django includes localhost, 127.0.0.1, and [::1] which are all fine
            for host in settings.ALLOWED_HOSTS:
                host:str
                if not (host.endswith(("localhost", ".local", ".lan"))
                        or host in {"127.0.0.1", "[::1]"}):
                    raise Exception(f"Cannot start public-ish instance '{host}' in DEBUG mode. "
                                     "Set DEBUG=False (or use .local host for local testing)")

        Group.autocomplete_config = AutocompleteConfig(
            ["pk", "name"],
            perms=["auth.view_group"]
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
        from screenx.utils.urls import path as ppath
        # urlpatterns = import_string(f"{settings.ROOT_URLCONF}.urlpatterns")
        p = ppath if self.secure_urls else path
        self.root_urlconf.append(p(self.prefix, include(f"{self.name}.urls")))

    def ready(self):
        if self.autohook_urls:
            self.hook_urls()

    def link_static_hook(self):
        link_static_hook()
