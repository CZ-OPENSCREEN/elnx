import logging
import os
import requests
import zipfile
import json
import shutil
import tempfile
import io

from django.conf import settings

from screenx.utils.file import join_path

logger = logging.getLogger(__name__)


# ruff: noqa: T201
def get_static_project(label, url, target_dir, copy_map):
    """
    Download and extract static project a copy it to static directory
    """
    se = join_path(settings.BASE_DIR, "static_external")
    os.makedirs(se, exist_ok=True)
    # if not os.path.exists(se):
    #     os.mkdir(se)
    td = join_path(se, target_dir)
    if os.path.exists(td):
        rm = False
        mf = join_path(td, "_meta.json")
        if os.path.exists(mf):
            try:
                with open(mf) as m:
                    meta = json.load(m)
                    old_url = meta.get("url")
                    if old_url != url:
                        print(f"Different version of {label} in settings")
                        rm = True
                    else:
                        print(f"Correct version of {label} found")
                        return
            except Exception as e:
                logger.warning("Error in metafile: %s of %s", e, label, exc_info=True)
                rm = True
        else:
            print(f"Metafile for {label} not present")
            rm = True
        if rm:
            print(f"Removign previous version of {label}")
            shutil.rmtree(td)
    else:
        print(f"{label} not found")
    with tempfile.TemporaryDirectory() as tmpdir:
        try:
            resp = requests.get(url, stream=True)
        except requests.exceptions.SSLError:
            resp = requests.get(url, stream=True, verify=False)
        if resp.status_code == 200:
            print(f"{label} downloaded")
            bio = io.BytesIO(resp.raw.read())

            zf = zipfile.ZipFile(bio)
            zf.extractall(tmpdir)
            os.mkdir(td)
            if callable(copy_map):
                copy_map = copy_map(tmpdir)
            for src, tgt in copy_map:
                shutil.move(
                    join_path(tmpdir, src),
                    join_path(td, tgt)
                )
            with open(join_path(td, "_meta.json"), "w") as m:
                json.dump({"url": url}, m)
            print("Done")
        else:
            raise Exception(f"Cannot download {label}")
