import os
import json
import subprocess
import importlib_metadata
import tempfile
import pathlib
import shutil
from git import Repo

from django.core.management.base import BaseCommand
from django.conf import settings
from django.apps import apps


def dir_type(d):
    nm_path = os.path.join(d, "node_modules")
    if os.path.exists(d) and os.path.isdir(nm_path):
        return d, nm_path
    raise ValueError(f"{nm_path} is not valid node_modules directory")


class Command(BaseCommand):

    def add_arguments(self, parser):
        parser.add_argument(
            "-d", "--directory=", type=dir_type, dest="directory", default="frontend"
        )
        parser.add_argument(
            "--old", dest="old", default=False, action="store_true"
        )
        parser.add_argument(
            "--unlink-old", dest="unlink_old", default=False, action="store_true"
        )

    _pd = None

    @property
    def pd(self):
        if self._pd is None:
            self._pd = importlib_metadata.packages_distributions()
        return self._pd

    def get_distribution(self, pkg_name):
        if pkg_name in self.pd:
            return importlib_metadata.distribution(self.pd[pkg_name][0])
        return None

    def handle(self, *args, **options):
        if options["unlink_old"]:
            dpath, nm_path = options["directory"]
            fedir = os.path.join(dpath, "src")
            for i in os.listdir(fedir):
                ip = os.path.join(fedir, i)
                if os.path.islink(ip):
                    os.unlink(ip)
                    print(f"{i} unlinked")

        if options["old"]:
            self.link_old(options["directory"])
        else:
            self.link_local(options["directory"])
        # self.link_new(options["directory"])

    def process_src_dir(self, src_dir, vue_path, meta):
        vue_dir = os.path.join(settings.BASE_DIR, "vue")
        if not os.path.exists(vue_dir):
            os.mkdir(vue_dir)
        src_dir = os.path.join(src_dir, vue_path)
        tgt_dir_name = os.path.split(vue_path)[1]
        tgt_dir = os.path.join(vue_dir, tgt_dir_name)
        if os.path.exists(tgt_dir):
            if os.path.islink(tgt_dir):
                print(" target is link")
                return tgt_dir
            mfpath = os.path.join(tgt_dir, "_meta.json")
            if os.path.exists(mfpath):
                with open(mfpath) as mf:
                    cmeta = json.load(mf)
                    if "commit_id" in meta:
                        if meta["commit_id"] == cmeta.get("commit_id"):
                            print(" matching commit")
                            return tgt_dir

                    elif meta.get("version", False) == cmeta.get("version"):
                        print(" matching version")
                        return tgt_dir
            shutil.rmtree(tgt_dir)
        shutil.copytree(src_dir, tgt_dir)
        print(" install new frontend")
        with open(os.path.join(tgt_dir, "_meta.json"), "w") as mf:
            json.dump(meta, mf)
        return tgt_dir

    def link_local(self, d):
        fe_apps = {}
        for name, cfg in apps.app_configs.items():

            # django app must contain __vue_frontend var in __init__.py
            # that contain relative path to vue src
            vue_frontend = getattr(cfg.module, "__vue_frontend", None)

            pkg_path = None
            # if django app is not a direct part od ScreenX, get corresponding vue
            # part (from git or local direcotry) on the side and copy it to vue dir
            if (
                vue_frontend
                and (
                    # is not inside project
                    not cfg.path.startswith(str(settings.BASE_DIR))
                    # is inside project but does not contain VUE folder
                    # e.g. when venv is inside project
                    or not os.path.exists(os.path.join(cfg.path, vue_frontend))
                )
            ):
                print(f"Check {name} frontend...", end="")
                dist = self.get_distribution(cfg.module.__name__)
                if dist:
                    origin = dist.origin
                    meta = {"version": dist.metadata.get("version")}
                    pth = pathlib.Path(origin.url)
                    if pth.as_posix().startswith("file:"):
                        print(" file source...", end="")
                        ldir = pth.as_posix().lstrip("file:")
                        pkg_path = self.process_src_dir(ldir, vue_frontend, meta)
                    elif hasattr(origin, "vcs_info"):
                        if origin.vcs_info.vcs == "git":
                            print(" GIT source...", end="")
                            meta["vcs"] = "git"
                            with tempfile.TemporaryDirectory() as td:
                                repo = Repo.clone_from(origin.url, td)
                                if hasattr(origin.vcs_info, "commit_id"):
                                    commit_id = origin.vcs_info.commit_id
                                    repo.git.checkout(commit_id)
                                    meta["commit_id"] = commit_id
                                pkg_path = self.process_src_dir(td, vue_frontend, meta)
                        else:
                            print(f"Unknown VCS '{origin.vcs_info.vcs}'")
                    else:
                        print(" unknown origin")
                vfd = os.path.join(settings.BASE_DIR, "vue", cfg.module.__name__)
                if vfd:
                    fe_apps[cfg.module.__name__] = vfd
                    print(" unknown origin, but frontend found")

            else:
                pkg_path = os.path.join(cfg.path, "vue", name)
            if not pkg_path:
                continue
            pkg_file = os.path.join(pkg_path, "package.json")
            # print(pkg_path, pkg_file)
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
