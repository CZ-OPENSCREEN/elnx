import os

from django.core.management.base import BaseCommand
from django.conf import settings
from django.apps import apps


class Command(BaseCommand):

    def handle(self, *args, **options):
        self.link_old()

    def link_new(self, d):
        pass

    def link_old(self):
        fe_apps = {}
        for name, cfg in apps.app_configs.items():
            if os.path.exists(os.path.join(cfg.path, "vue", name)):
                fe_apps[name] = cfg
        fedir = os.path.join(settings.BASE_DIR, "vue_frontend", "src")

        for i in os.listdir(fedir):
            ip = os.path.join(fedir, i)
            if os.path.islink(ip):
                if i in fe_apps:
                    del fe_apps[i]
                else:
                    os.unlink(ip)
                    print(f"{i} unlinked")
        for name, cfg in fe_apps.items():
            os.symlink(
                os.path.join(cfg.path, "vue", name),
                os.path.join(settings.BASE_DIR, "vue_frontend", "src", name)
            )
            print(f"{name} linked")
