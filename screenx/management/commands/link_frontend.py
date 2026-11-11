import os
import json
import errno
from screenx.utils.file import join_path
import importlib_metadata
import tempfile
import pathlib
import shutil
from git import Repo

from django.core.management.base import BaseCommand
from django.conf import settings
from django.apps import apps


def dir_type(d):
    vc_path = join_path(d, "vite.config.js")
    if os.path.exists(d):
        return d, vc_path
    raise ValueError(f"{vc_path} is not valid frontend directory")


class Command(BaseCommand):

    def add_arguments(self, parser):
        parser.add_argument(
            "-d", "--directory=", type=dir_type, dest="directory", default=os.path.join("screenx", "frontend")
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
        self.link_local(options["directory"])

    def process_src_dir(self, src_dir, vue_path, meta, frontend_dir):
        vue_abs_path = os.path.join(src_dir, meta["name"], vue_path)
        if not os.path.exists(vue_abs_path):
            raise Exception("Vue frontend not found")

        subname = None
        with open(os.path.join(vue_abs_path, "package.json")) as pac:
            data = json.load(pac)
            pn = data["name"]
            assert pn.startswith("@screenx/"), f"Unexpected package name {pn}"
            subname = pn.split("/")[1]
            tgt_dir_name = subname
        fep = os.path.join(frontend_dir, "packages")
        if not os.path.exists(fep):
            os.mkdir(fep)
        tgt_dir = join_path(fep, tgt_dir_name)
        if os.path.exists(tgt_dir):
            if os.path.islink(tgt_dir):
                print(" target is link")
                return tgt_dir, subname
            mfpath = join_path(tgt_dir, "_meta.json")
            if os.path.exists(mfpath):
                with open(mfpath) as mf:
                    cmeta = json.load(mf)
                    if "commit_id" in meta:
                        if meta["commit_id"] == cmeta.get("commit_id"):
                            print(" matching commit")
                            return tgt_dir, subname

                    elif meta.get("version", False) == cmeta.get("version"):
                        print(" matching version")
                        return tgt_dir, subname
            shutil.rmtree(tgt_dir)
        shutil.copytree(vue_abs_path, tgt_dir)
        print(" install new frontend")
        with open(join_path(tgt_dir, "_meta.json"), "w") as mf:
            json.dump(meta, mf)
        return tgt_dir, subname

    def link_local(self, d):
        fe_apps = {}
        copied, subnames = set(), set()
        pkg_dir = os.path.join(d[0], "packages")
        if not os.path.exists(pkg_dir):
            os.mkdir(pkg_dir)
        for p in os.listdir(pkg_dir):
            ppath = os.path.join(pkg_dir, p)
            if os.path.islink(ppath):
                try:
                    os.stat(ppath)
                except OSError as err:
                    if err.errno == errno.ENOENT:
                        os.unlink(ppath)
                    else:
                        raise
        for name, cfg in apps.app_configs.items():

            # django app must contain __vue_frontend var in __init__.py
            # that contain relative path to vue src
            vue_frontend = getattr(cfg.module, "__vue_frontend", None)
            pkg_path = None
            # if django app is not a direct part od ScreenX, get corresponding vue
            # part (from git or local directory) on the side and copy it to vue dir
            if (
                vue_frontend
                and (
                    # is not inside project
                    not cfg.path.startswith(str(settings.BASE_DIR))
                    # is inside project but does not contain VUE folder
                    # e.g. when venv is inside project
                    or not os.path.exists(join_path(cfg.path, vue_frontend))
                )
            ):
                print(f"Check {name} frontend...", end="")
                dist = self.get_distribution(cfg.module.__name__)
                if dist:
                    origin = dist.origin
                    meta = {"version": dist.metadata.get("version"), "name": name}
                    pth = pathlib.Path(origin.url)
                    if pth.as_posix().startswith("file:"):
                        print(" file source...", end="")
                        ldir = pth.as_posix().lstrip("file:")
                        pkg_path, subname = self.process_src_dir(ldir, vue_frontend, meta, d[0])
                        copied.add(pkg_path)
                        subnames.add(subname)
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
                                pkg_path, subname = self.process_src_dir(td, vue_frontend, meta, d[0])
                                copied.add(pkg_path)
                                subnames.add(subname)
                        else:
                            print(f"Unknown VCS '{origin.vcs_info.vcs}'")
                    else:
                        print(" unknown origin")
                else:
                    vfd = join_path(settings.BASE_DIR, "vue", cfg.module.__name__)
                    if vfd and os.path.exists(vfd):
                        pkg_path = vfd
                        print(" unknown origin, but frontend found")

            else:
                pkg_path = join_path(cfg.path, "vue", name)
            if not pkg_path:
                continue
            pkg_file = join_path(pkg_path, "package.json")
            if os.path.exists(pkg_file):
                with open(pkg_file) as of:
                    try:
                        pkg = json.load(of)
                    except Exception:
                        of.seek(0)
                        print(of.read())
                        raise
                    fe_apps[pkg["name"]] = pkg_path

        current = os.listdir(pkg_dir)
        subnames = set()
        for app, pth in fe_apps.items():
            subname = app.split("/")[1]
            subnames.add(subname)
            if pth in copied:
                continue
            pkg_pth = os.path.join(pkg_dir, subname)
            if os.path.exists(pkg_pth) and not os.path.islink(pkg_pth):
                shutil.rmtree(pkg_pth)
            if not os.path.exists(pkg_pth):
                os.symlink(os.path.relpath(pth, pkg_dir), os.path.join(pkg_dir, subname))
        for to_rm in set(current) - subnames:
            pth = os.path.join(pkg_dir, to_rm)
            if os.path.islink(pth):
                os.unlink(pth)
            else:
                shutil.rmtree(pth)
