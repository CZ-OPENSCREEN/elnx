import os

from django.utils.module_loading import autodiscover_modules
from django.apps import AppConfig
from django.conf import settings

from screenx import utils_static


class ScreenxConfig(AppConfig):
    name = 'screenx'
    verbose_name = "Screenx base app"

    def ready(self):
        autodiscover_modules("imports")

    def link_static_hook(self):
        ku = getattr(settings, "KETCHER_URL", None)

        def copy_map(d):
            res = []
            for f in os.listdir(os.path.join(d, "standalone")):
                res.append((os.path.join("standalone", f), ""))
            return res

        if ku:
            utils_static.get_static_project(
                "ketcher", ku, "ketcher", copy_map
            )
