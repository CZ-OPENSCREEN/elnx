import json
import logging
import tempfile
import os
import zipfile
from pathlib import Path

from django.views import View
from django.http import JsonResponse, HttpResponseBadRequest, HttpRequest
from taggit.utils import parse_tags
from django.db import transaction

from screenx.imports import extract_archive
from screenx.file_utils import join_path, sanitize_filename

from .api.serializers import CollectionSerializer
from . import utils_db as dbutils
from . import models
from .utils import COLLECTION_FILEDS
from .views import project_summary
from .tasks import import_records as import_records_task

logger = logging.getLogger(__name__)
from .tasks import import_eln_records as import_eln_records_task
from .imports import NotebookImport


class CollectionsView(View):

    @classmethod
    def get_collection_tree(cls, req: HttpRequest, **kwargs):
        # all_collections = None
        # try:
        #     all_collections = bool(int(req.GET.get("all")))
        # except (ValueError, TypeError):
        #     pass
        proj, collection = dbutils.get_project_collection(kwargs, allow_template=False)
        colls = dbutils.get_collections(proj)
        if len(colls):
            collections = CollectionSerializer(
                colls, many=True,
                allowed=COLLECTION_FILEDS
            )
            return JsonResponse({
                "collections": collections.data,
                "project": {
                    "summary": collections.child._summary.get(None),
                    "has_concept": collections.child._has_concept[None],
                }
            })
        else:
            return JsonResponse({
                "collections": [],
                "project": project_summary(proj.pk),
            })

    @classmethod
    def get_child_collections(cls, req: HttpRequest, collection: int):
        try:
            return JsonResponse({
                "collections": CollectionSerializer(
                    models.Collection.objects.filter(parent_id=collection),
                    many=True, allowed=COLLECTION_FILEDS
                ).data
            })
        except Exception:
            logger.warning("get_child_collections failed", exc_info=True)
            return HttpResponseBadRequest()

    @transaction.atomic
    def post(self, req: HttpRequest):
        proj, coll = dbutils.get_project_collection(req.POST, allow_template=False)
        dbutils.perm_check(req.user, proj)
        name = req.POST.get("name")
        # if models.Collection.objects.filter(
        #     project=proj, parent=coll, name__iexact=name
        # ).count() > 0:
        #     return JsonResponse({
        #         "status": False,
        #         "message": f"Collection named {name} already exists in this branch"
        #     })
        # new_col = models.Collection(
        #     project=proj, parent=coll, name=name
        # )
        new_col = models.Collection.objects.create(project=proj, parent=coll, name=name)
        new_col.move_to(coll, "last-child")
        tags = req.POST.get("tags")
        if tags:
            new_col.tags.add(*parse_tags(tags))
        # new_col.save()
        return JsonResponse({
            "status": True,
            "object": CollectionSerializer(new_col, allowed=COLLECTION_FILEDS).data,
        })

    @transaction.atomic
    def patch(self, req: HttpRequest):
        data = json.loads(req.body)
        proj, col = dbutils.get_project_collection(data, allow_template=False)
        dbutils.perm_check(req.user, proj)

        action = data.get("action", "move")
        if action == "sort":
            order = data["order"]
            # with models.Collection.objects.delay_mptt_updates():
            # colls = {c.pk: c for c in models.Collection.objects.filter(parent=col)}
            for cid in order:
                # child = colls.get(cid)
                child = models.Collection.objects.get(pk=cid)
                if child:
                    child.move_to(col, "last-child")
            return JsonResponse({"status": True})

        pid = data.get("target")
        coll_fltr = {"pk": pid} if pid else {
            "project": proj,
            "level": 0
        }
        new_parent = models.Collection.objects.get(**coll_fltr)
        col.move_to(new_parent)
        return JsonResponse({
            "status": True,
        })

    @transaction.atomic
    def put(self, req: HttpRequest):
        data = json.loads(req.body)
        proj, col = dbutils.get_project_collection(data, allow_template=False)
        dbutils.perm_check(req.user, proj)
        try:
            name = data.get("name")
            if name:
                col.name = name
                col.save()
                return JsonResponse({
                    "status": True,
                    "object": CollectionSerializer(col, allowed=COLLECTION_FILEDS).data
                })
            else:
                raise Exception("Name not given")
        except Exception as e:
            logger.warning("Collection put failed", exc_info=True)
            return JsonResponse({
                "status": False,
                "message": str(e),
            })

    @transaction.atomic
    def delete(self, req: HttpRequest):
        data = json.loads(req.body)
        proj, col = dbutils.get_project_collection(data, allow_template=False)
        dbutils.perm_check(req.user, proj)
        cols = col.get_descendants()
        del_ids = [c.pk for c in [col, *cols]]
        q = models.Record.objects.filter(collection_id__in=del_ids)
        recs = q.count()
        if recs:
            return JsonResponse({
                "status": False,
                "message": (
                    f"Only empty collections can be deleted, there is {recs} record(s) "
                    "in this collection tree."
                )
            })
        dc, _ = col.delete()
        return JsonResponse({
            "status": True,
            "deleted": del_ids,
        })


class RecSort(View):

    @transaction.atomic
    def post(self, req: HttpRequest, **kwargs):
        proj, col = dbutils.get_project_collection(kwargs, allow_template=False)
        dbutils.perm_check(req.user, proj)
        ids = [int(i) for i in req.POST.getlist("ids[]")]
        col.custom_sort = ids
        col.save()

        return JsonResponse({"status": True})

    @transaction.atomic
    def delete(self, req: HttpRequest, **kwargs):
        proj, col = dbutils.get_project_collection(kwargs, allow_template=False)
        dbutils.perm_check(req.user, proj)
        col.custom_sort = None
        col.save()
        return JsonResponse({"status": True})


def import_records(req: HttpRequest):
    file = req.FILES.get("file")
    if file is None or file.name is None:
        return HttpResponseBadRequest()
    filename = sanitize_filename(file.name)
    extension = Path(filename).suffix.lower()
    td = tempfile.mkdtemp()

    data = req.POST
    params = {}

    # when importing inside a project
    if "project" in data:
        params["project"] = data["project"]
        if "collection" in data:
            params["collection"] = data["collection"]

    extracted_path = join_path(td, filename)

    if extension == ".eln":
        os.makedirs(extracted_path, exist_ok=True)

        with zipfile.ZipFile(file, 'r') as zf:
            zf.extractall(extracted_path)

        entries = os.listdir(extracted_path)
        if len(entries) == 1:
            single_entry_path = os.path.join(extracted_path, entries[0])
            if os.path.isdir(single_entry_path):
                extracted_path = single_entry_path

        res = import_eln_records_task.delay(req.user.pk, extracted_path, **params)
    else:
        extract_archive(file, filename, extracted_path)
        ni = NotebookImport(request=req)
        res = import_records_task.delay(req.user.pk, td, filename, ni.extra_params(), **params)
    return JsonResponse({
        "taskId": res.id,
    })
