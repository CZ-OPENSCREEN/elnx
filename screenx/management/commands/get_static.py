import os
import shutil

from django.core.management.base import BaseCommand
# from django.apps import apps
from django.core.management import call_command
from django.conf import settings


class Command(BaseCommand):

    def handle(self, *args, **options):

        # cfg = apps.get_app_config("screenx")
        # vue_dir = os.path.join(cfg.path, "static", "vue")
        vue_dir = os.path.join(settings.BASE_DIR, settings.VUE_BUILD_DIR)
        if os.path.exists(vue_dir):
            call_command("collectstatic", interactive=False, clear=True)
            shutil.rmtree(vue_dir)
        call_command("link_static", no_links=True)
