import datetime
import os
from typing import Annotated, Iterable, TypedDict, override
# import zipfile
# import shutil
# import io
# import tempfile
# import requests
# from django.apps import AppConfig
from screenx.apps import ScreenxURLsAutohook
from django.conf import settings
from django.urls import include, path, reverse
from . import settings as s  # noqa

from screenx import utils
from screenx.utils_static import get_static_project


class ProjectNotebookDict(TypedDict):
    url: str
    records: Annotated[int, "Number of notebook records in this project"]
    collections: Annotated[int, "Number of notebook collections in the project"]
    # TODO: why False instead like None?
    modified: Annotated[bool | datetime.datetime, "Last time a record was modified or created"]
    approved: Annotated[bool | datetime.datetime, "Last time a record was approved"]

def project_notebooks(instance_ids: Iterable[int]) -> dict[int, ProjectNotebookDict]:
    from sxnotebook.models import RecordVersion

    records = RecordVersion.objects.filter(
        record__project_id__in=instance_ids, latest=True
    ).order_by("-created").values(
        "record__project_id", "created", "approved_time", "record__collection_id"
    )
    # print(utils.group_by(records, "record__project_id"))
    # return utils.group_by(records, "record__project_id")
    proj2recs = utils.group_by(records, "record__project_id")
    ret: dict[int, ProjectNotebookDict] = {}
    for iid in instance_ids:
        res: ProjectNotebookDict = {
            "url": reverse("notebook:project", args=(iid, )),
            "records": 0,
            "collections": 0,
            "modified": False,
            "approved": False,
        }
        recs = proj2recs.get(iid)

        if recs:
            approved = [x["approved_time"] for x in recs if x["approved_time"] is not None]
            collections = utils.setify(recs, "record__collection_id")

            if len(approved):
                approved.sort(reverse=True)
                approved = approved[0]
            else:
                approved = False

            res.update({
                "records": len(recs),
                "modified": recs[0]["created"],
                "approved": approved,
                "collections": len([x for x in collections if x is not None])
            })
        ret[iid] = res
    return ret

    # self._project2records = utils.group_by(records, "record__project_id")


class SxnotebookConfig(ScreenxURLsAutohook):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'sxnotebook'
    default = True
    prefix = "notebooks/"

    def hook_urls(self):
        from sxnotebook.views import NotebookBrowse
        from sxnotebook import urls
        self.root_urlconf.extend([
            path("notebooks/", include((NotebookBrowse.urls(), NotebookBrowse.app_namespace))),
            path("notebook/", include((urls.base_urlpatterns, urls.app_name)))
        ])

    def hook_browse(self, browse):
        browse.hook(
            "detail", "sxnotebook", "ProjectNotebook",
            props={"name": "right-top", "sort": 10}
        )
        browse.hook(
            "browseTable", "sxnotebook", "ProjectNotebookBrowse",
            props={"after": "name", "name": "notebook", "label": "ELN"}
        )
        browse.hook_include("detail", "notebook")
        browse.hook_include("browse", "notebook")

    def ready(self):
        super().ready()
        from screenx.views_projects import ProjectBrowse
        from screenx.api.serializers import ProjectSerializer

        from .views import NotebookBrowse

        ProjectSerializer.hook("notebook", project_notebooks)

        for b in [ProjectBrowse, NotebookBrowse]:
            self.hook_browse(b)

    @override
    def link_static_hook(self):
        super().link_static_hook()
        mpu = getattr(settings, "MINIPAINT_URL", None)

        def copy_map(d):
            bd = os.listdir(d)[0]
            res = []
            for tgt in ["dist", "images", "index.html"]:
                res.append((utils.join_path(bd, tgt), ""))
            return res

        if mpu:
            get_static_project(
                "miniPaint", mpu, "miniPaint", copy_map
            )
