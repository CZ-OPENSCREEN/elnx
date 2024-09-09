import os
# import shutil
import json

from django.core.management.base import BaseCommand
# from django.apps import apps
from django.core.management import call_command
from django.conf import settings


class Command(BaseCommand):

    def handle(self, *args, **options):
        # check if the compiled VUE files are correctly in static DIR
        stats_file = settings.WEBPACK_LOADER["DEFAULT"]["STATS_FILE"]
        correct_static = True
        with open(stats_file) as sf:
            data = json.load(sf)
            c = 0
            for f in data["assets"].values():
                static_path = os.path.join(settings.STATIC_ROOT, "vue", f["name"])
                if not os.path.exists(static_path):
                    correct_static = False
                    break
                c += 1
                if c >= 20:
                    break
        if not correct_static:
            call_command("collectstatic", interactive=False, clear=True)
        call_command("link_static", no_links=True)
