import os
import zipfile
import shutil
import io
import tempfile
import requests
from django.apps import AppConfig
from django.conf import settings


class SxnotebookConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'sxnotebook'

    def ready(self):
        from . import imports
        settings.SCREENX_IMPORT.extend([imports.NotebookImport])

    def link_static_hook(self):
        mpu = getattr(settings, "MINIPAINT_URL", None)
        mppath = os.path.join(settings.BASE_DIR, "static", "miniPaint")
        if not mpu:
            return
        if os.path.exists(mppath):
            return
        with tempfile.TemporaryDirectory() as tmpdir:
            resp = requests.get(mpu, stream=True)
            if resp.status_code == 200:
                bio = io.BytesIO(resp.raw.read())

                zf = zipfile.ZipFile(bio)
                zf.extractall(tmpdir)
                mpd = os.listdir(tmpdir)[0]
                emp = os.path.join(tmpdir, mpd)
                os.mkdir(mppath)
                shutil.move(os.path.join(emp, "dist"), mppath)
                shutil.move(os.path.join(emp, "images"), mppath)
                shutil.move(os.path.join(emp, "index.html"), mppath)
            else:
                raise Exception("Cannot download miniPaint")
