import json

from django.views import View
from django.http import JsonResponse, HttpResponseBadRequest
from taggit.utils import parse_tags

from .api.serializers import CollectionSerializer
from . import utils_db as dbutils
from . import models
from .utils import COLLECTION_FILEDS
from .views import project_summary


class CollectionsView(View):

    @classmethod
    def get_collection_tree(cls, req, **kwargs):
        # all_collections = None
        # try:
        #     all_collections = bool(int(req.GET.get("all")))
        # except (ValueError, TypeError):
        #     pass
        proj, collection = dbutils.get_project_collection(kwargs)
        colls = dbutils.get_collections(proj, collection, True)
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
    def get_child_collections(cls, req, collection):
        try:
            return JsonResponse({
                "collections": CollectionSerializer(
                    models.Collection.objects.filter(parent_id=collection),
                    many=True, allowed=COLLECTION_FILEDS
                ).data
            })
        except Exception:
            return HttpResponseBadRequest()

    def post(self, req):
        proj, coll = dbutils.get_project_collection(req.POST)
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

    def patch(self, req):
        data = json.loads(req.body)
        proj, col = dbutils.get_project_collection(data)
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
        new_parent = models.Collection.objects.get(pk=pid) if pid else None
        # col.parent_id = data.get("target") or None
        col.move_to(new_parent)
        # col.save()
        # success(req, f"Collection {col.name} moved")
        return JsonResponse({
            "status": True,
            # "collection": CollectionSerializer(
            #     new_parent, allowed=COLLECTION_FILEDS
            # ).data if pid else None
        })

    def put(self, req):
        data = json.loads(req.body)
        proj, col = dbutils.get_project_collection(data)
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
            return JsonResponse({
                "status": False,
                "message": str(e),
            })

    def delete(self, req):
        data = json.loads(req.body)
        proj, col = dbutils.get_project_collection(data)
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

    def post(self, req, **kwargs):
        proj, col = dbutils.get_project_collection(kwargs)
        dbutils.perm_check(req.user, proj)
        ids = [int(i) for i in req.POST.getlist("ids[]")]
        col.custom_sort = ids
        col.save()

        return JsonResponse({"status": True})

    def delete(self, req, **kwargs):
        proj, col = dbutils.get_project_collection(kwargs)
        dbutils.perm_check(req.user, proj)
        col.custom_sort = None
        col.save()
        return JsonResponse({"status": True})
