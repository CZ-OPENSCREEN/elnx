import os

from django.core.management.base import BaseCommand
# from django.conf import settings
from django.apps import apps


def dir_type(d):
    nm_path = os.path.join(d, "node_modules")
    if os.path.exists(d) and os.path.isdir(nm_path):
        return d, nm_path
    raise ValueError(f"{nm_path} is not valid node_modules directory")


class Command(BaseCommand):

    def add_arguments(self, parser):
        parser.add_argument(
            "-d", "--directory=", type=dir_type, dest="directory", default="vue_frontend"
        )
        parser.add_argument(
            "--unlink-old", dest="unlink_old", default=False, action="store_true"
        )

    def handle(self, *args, **options):
        if options["unlink_old"]:
            dpath, nm_path = options["directory"]
            fedir = os.path.join(dpath, "src")
            for i in os.listdir(fedir):
                ip = os.path.join(fedir, i)
                if os.path.islink(ip):
                    os.unlink(ip)
                    print(f"{i} unlinked")
            return
        self.link_old(options["directory"])
        self.link_new(options["directory"])

    def link_new(self, d):
        fe_apps = {}
        for name, cfg in apps.app_configs.items():
            if os.path.exists(os.path.join(cfg.path, "vue", name)):
                if name == "screenx":
                    name = "core"
                fe_apps[name] = cfg
        dpath, nm_path = d
        sxpath = os.path.join(nm_path, "@screenx")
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

    def link_old(self, d):
        fe_apps = {}
        for name, cfg in apps.app_configs.items():
            if os.path.exists(os.path.join(cfg.path, "vue", name)):
                fe_apps[name] = cfg

        dpath, nm_path = d
        fedir = os.path.join(dpath, "src")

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
                os.path.join(dpath, "src", name)
            )
            print(f"{name} linked")
