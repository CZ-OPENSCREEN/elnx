import os
import json
import subprocess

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
            "--old", dest="old", default=False, action="store_true"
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
        if options["old"]:
            self.link_old(options["directory"])
        else:
            self.link_local(options["directory"])
        # self.link_new(options["directory"])

    def link_local(self, d):
        fe_apps = {}
        for name, cfg in apps.app_configs.items():
            pkg_path = os.path.join(cfg.path, "vue", name)
            pkg_file = os.path.join(pkg_path, "package.json")
            if os.path.exists(pkg_file):
                with open(pkg_file) as of:
                    try:
                        pkg = json.load(of)
                    except Exception:
                        of.seek(0)
                        print(of.read())
                        raise
                    fe_apps[pkg["name"]] = pkg_path
            # if os.path.exists(os.path.join(cfg.path, "vue", name)):
            #     if name == "screenx":
            #         name = "core"
            #     fe_apps[name] = cfg
        fe_path = d[0]
        with open(os.path.join(fe_path, "package.json")) as of:
            pkg = json.load(of)
            scr_apps = set()
            for dep in (pkg.get("dependencies") or {}).keys():
                if dep.startswith("@screenx"):
                    scr_apps.add(dep)
            fe_apps_keys = set(fe_apps.keys())
            for rm_app in scr_apps - fe_apps_keys:
                subprocess.run(
                    ["npm", "uninstall", rm_app],
                    capture_output=True, cwd=fe_path, check=True
                )
                print(f"{rm_app} unlinked")

            for i_app in fe_apps_keys - scr_apps:
                # app = fe_apps[i_app]
                pkg_path = fe_apps[i_app]

                subprocess.run(
                    ['npm', 'install', pkg_path],
                    # ["npm", "install", os.path.join(app.path, "vue", app.name)],
                    capture_output=True, cwd=fe_path, check=True
                )
                print(f"{i_app} linked")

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
