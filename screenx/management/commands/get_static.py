import os
# import shutil
import json

from django.core.management.base import BaseCommand
# from django.apps import apps
from django.core.management import call_command
from django.conf import settings

from screenx.file_utils import join_path


class Command(BaseCommand):

    def handle(self, *args, **options):
        # check if the compiled VUE files are correctly in static DIR
        # stats_file = settings.WEBPACK_LOADER["DEFAULT"]["STATS_FILE"]
        manifest = join_path(settings.BASE_DIR, "assets", "manifest.json")
        with open(manifest) as mf:
            data = json.load(mf)
            for f in data.values():
                static_path = join_path(settings.STATIC_ROOT, f["file"])
                if not os.path.exists(static_path):
                    call_command("collectstatic", interactive=False, clear=True)
                    break
