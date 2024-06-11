import os

from django.core.management.base import BaseCommand
from django.apps import apps
from django.conf import settings


class Command(BaseCommand):
    def handle(self, *args, **options):

        links = [(
            os.path.join(settings.BASE_DIR, settings.VUE_BUILD_DIR),
            os.path.join(settings.BASE_DIR, "static", "vue")
        )]
        for app in apps.get_app_configs():
            app_static_dir = os.path.join(app.path, "static", app.label)
            link_dest = os.path.join(settings.BASE_DIR, "static", app.label)
            links.append((app_static_dir, link_dest))
            if hasattr(app, "link_static_hook"):
                app.link_static_hook()

        for src, dest in links:
            if os.path.exists(src) and not os.path.exists(dest):
                os.symlink(src, dest)
