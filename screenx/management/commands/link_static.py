import os

from django.core.management.base import BaseCommand
from django.apps import apps
from django.conf import settings

from screenx.file_utils import join_path


class Command(BaseCommand):

    def add_arguments(self, parser):
        parser.add_argument(
            "--no-links", dest="no_links", action="store_true", default=False,
            help="Don't create links, just run hooks"
        )

    def handle(self, *args, **options):

        links = [(
            join_path(settings.BASE_DIR, settings.VUE_BUILD_DIR),
            join_path(settings.BASE_DIR, "static", "vue")
        )]
        for app in apps.get_app_configs():
            app_static_dir = join_path(app.path, "static", app.label)
            link_dest = join_path(settings.BASE_DIR, "static", app.label)
            links.append((app_static_dir, link_dest))
            if hasattr(app, "link_static_hook"):
                app.link_static_hook()

        if not options["no_links"]:
            for src, dest in links:
                if os.path.exists(src) and not os.path.exists(dest):
                    os.symlink(src, dest)
