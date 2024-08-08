import os
# import zipfile
# import shutil
# import io
# import tempfile
# import requests
from django.apps import AppConfig
from django.conf import settings

from screenx.utils_static import get_static_project


class SxnotebookConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'sxnotebook'

    # def ready(self):
    #     from . import imports
    #     settings.SCREENX_IMPORT.extend([imports.NotebookImport])

    def link_static_hook(self):
        mpu = getattr(settings, "MINIPAINT_URL", None)

        def copy_map(d):
            bd = os.listdir(d)[0]
            res = []
            for tgt in ["dist", "images", "index.html"]:
                res.append((os.path.join(bd, tgt), ""))
            return res

        if mpu:
            get_static_project(
                "miniPaint", mpu, "miniPaint", copy_map
            )
