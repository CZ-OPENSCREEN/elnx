import uuid
import hashlib
import os

from django.http import Http404, HttpResponseBadRequest, JsonResponse
from django.urls import reverse
from django.core.files import File

from screenx.base import ScreenxView
from screenx.models import Project, ProjectRole
from screenx.api.serializers import ProjectSerializer
from screenx.utils import parse_request_data
from screenx.forms import ScreenxSerializer

from screenx import utils
from .api.serializers import RecordSerializer, CollectionSerializer, RecordVersionSerialzier
from . import models
from .forms import RecordForm


class NotebookView(ScreenxView):

    title = "Notebook"
    app = "notebook"

    def init_data(self):
        ret = super().init_data()
        rma = self.request.resolver_match.kwargs
        if "obj" in rma:
            try:
                proj = Project.objects.get(pk=rma["obj"])
                collection = None
                if "collection" in rma:
                    collection = models.Collection.objects.get(
                        pk=rma["collection"], project=proj
                    )
                elif "collection-slug" in rma:
                    collection = models.Collection.objects.get(
                        slug=rma["collection-slug"], project=proj
                    )

                ret["collection"] = CollectionSerializer(collection).data if collection else None

                records = models.Record.objects.filter(
                    project=proj,
                    collection=collection,
                ).order_by("-created")

                ret["initRecords"] = RecordSerializer(records, include=["latest"], many=True).data

                ret["collections"] = CollectionSerializer(
                    models.Collection.objects.filter(
                        project=proj,
                        parent=collection
                    ), many=True, include=["summary"]
                ).data

                ret["project"] = ProjectSerializer(proj, include=["roles"]).data
                ret["form"] = ScreenxSerializer(RecordForm()).get_result()

            except (Project.DoesNotExist, models.Collection.DoesNotExist):
                raise Http404
            except Exception as e:
                ret["error"] = str(e)

        else:
            roles = ProjectRole.Roles
            projs = Project.objects.filter(
                projectrole__user=self.request.user,
                projectrole__role__in=[roles.supervisor, roles.screener],

            ).distinct()

            proj_ser = ProjectSerializer(projs, many=True, include=["roles", "collections"]).data

            proj2records = utils.group_by(
                models.RecordVersion.objects.filter(record__project__in=projs, concept=False, latest=True)
                    .values("record__project_id", "created")
                    .order_by("-created"),
                "record__project_id"
            )

            for p in proj_ser:
                p["notebook_url"] = reverse("notebook:project", args=[p["pk"]])
                p["record_count"] = len(proj2records[p["pk"]])
                p["edited"] = proj2records[p["pk"]][0]["created"]

            ret["projects"] = proj_ser

        return ret

    def set_files(self, rv, data):
        files = data.getlist("file")
        if files:
            fobjs = models.RecordFile.objects.filter(id__in=files)
            rv.files.set(fobjs)

    def post(self, req, obj, collection=None):
        proj = Project.objects.get(pk=obj)
        col = None
        if collection:
            col = models.Collection.objects.get(pk=collection)
        concept_obj = None
        # concept = req.POST.get("concept")
        # if concept:
        #     try:
        #         concept_obj = models.RecordVersion(
        #             record__project=proj, collection=col, user=req.user, concept=True
        #         )
        #     except models.RecordVersion.DoesNotExist:
        #         pass
        form = RecordForm(req.POST, instance=concept_obj)
        if form.is_valid():
            obj = form.instance
            obj.user = req.user
            record = models.Record(
                project=proj, collection=col, user=req.user
            )
            record.save()
            obj.record = record
            obj.save()
            self.set_files(obj, req.POST)
            return JsonResponse({
                "status": True,
                "object": RecordSerializer(record, include=["latest"]).data,
            })
        else:
            return JsonResponse({
                "status": False,
                "form": ScreenxSerializer(form).get_result()
            })

    def put(self, req, obj):
        data, files = parse_request_data(req)
        rec = models.Record.objects.get(pk=obj)
        form = RecordForm(data)
        if form.is_valid():
            obj = form.instance
            obj.user = req.user
            obj.record = rec
            obj.save()
            self.set_files(obj, data)
            return JsonResponse({
                "status": True,
                "object": RecordSerializer(rec, include=["latest"]).data,
            })
        else:
            return JsonResponse({
                "status": False,
                "form": ScreenxSerializer(form).get_result()
            })

    @classmethod
    def upload_file(cls, req):
        if req.method == "POST" and req.FILES and "files" in req.FILES:
            res = []
            for f in req.FILES.getlist("files"):
                fid = str(uuid.uuid4())
                while models.RecordFile.objects.filter(id=fid).count() > 0:
                    fid = str(uuid.uuid4())
                md5 = hashlib.md5(f.read()).hexdigest()
                f.seek(0)
                print(f.content_type)
                f = models.RecordFile(
                    id=fid,
                    file=File(f),
                    name=os.path.basename(f.name),
                    type=f.content_type,
                    md5hash=md5,
                )
                f.save()
                res.append({
                    "name": f.name,
                    "id": f.pk,
                    "type": f.type
                })
            return JsonResponse({
                "files": res
            })
        return HttpResponseBadRequest()

    @classmethod
    def add_collection(cls, req):
        if req.method == "POST":
            try:
                pid = req.POST.get("project")
                cid = req.POST.get("parent")
                name = req.POST.get("name")
                project = Project.objects.get(pk=pid)
                collection = None
                if cid:
                    collection = models.Collection.objects.get(pk=cid)
                new_col = models.Collection(
                    project=project, parent=collection, name=name
                )
                new_col.save()
                return JsonResponse({
                    "status": True,
                    "object": CollectionSerializer(new_col).data,
                })
            except Exception as e:
                print(e)

        return HttpResponseBadRequest()

    @classmethod
    def record_versions(cls, req, record):
        res = models.RecordVersion.objects.filter(
            record_id=record, latest=False, concept=False
        ).values_list("pk", "created").order_by("created")

        return JsonResponse({
            "results": [{"id": pk, "created": c.isoformat()} for pk, c in res],
        })

        # return JsonResponse({
        #     "results": RecordVersionSerialzier(res, many=True, include=["files"])
        # })

    @classmethod
    def get_version(cls, req, version):
        return JsonResponse({
            "object": RecordVersionSerialzier(
                models.RecordVersion.objects.get(pk=version), include=["files"]
            ).data
        })
