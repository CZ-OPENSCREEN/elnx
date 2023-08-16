import os

from django.core.management.base import BaseCommand
from django.conf import settings
from django.apps import apps


def dir_type(d):
    dpath = os.path.join(d, "node_modules")
    if os.path.exists(d) and os.path.isdir(dpath):
        return dpath
    raise ValueError(f"{dpath} is not valid node_modules directory")


class Command(BaseCommand):

    def add_arguments(self, parser):
        parser.add_argument(
            "-d", "--directory=", type=dir_type, dest="directory", default="vue_frontend"
        )

    def handle(self, *args, **options):
        self.link_old()
        self.link_new(options["directory"])

    def link_new(self, d):
        fe_apps = {}
        for name, cfg in apps.app_configs.items():
            if os.path.exists(os.path.join(cfg.path, "vue", name)):
                if name == "screenx":
                    name = "core"
                fe_apps[name] = cfg

        sxpath = os.path.join(d, "@screenx")
        if not os.path.exists(sxpath):
            os.mkdir(sxpath)

        for i in os.listdir(sxpath):
            ip = os.path.join(sxpath, i)
            if os.path.islink(ip):
                if i in fe_apps:  # already linked
                    del fe_apps[i]
                else:
                    os.unlink(ip)
                    print(f"{i} unlinked [NEW]")
        for name, cfg in fe_apps.items():
            os.symlink(
                os.path.join(cfg.path, "vue", cfg.name),
                os.path.join(sxpath, name)
            )
            print(f"{name} linked [NEW]")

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
