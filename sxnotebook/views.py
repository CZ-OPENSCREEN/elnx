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

from .api.serializers import RecordSerializer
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
                records = models.Record.objects.filter(
                    project=proj,
                    collection=collection,
                )
                ret["records"] = RecordSerializer(records, many=True).data
                collections = []
                for pk, name, slug in models.Collection.objects.filter(
                    project=proj, parent=collection
                ).values_list("pk", "name", "slug"):
                    collections.append({
                        "name": name,
                        "url": reverse(
                            f"notebook:collection{'-slug' if slug else ''}",
                            args=[proj.pk, slug or pk]
                        )
                    })
                ret["collections"] = collections
                ret["project"] = ProjectSerializer(proj).data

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
            proj_ser = ProjectSerializer(projs, many=True).data
            for p in proj_ser:
                p["notebook_url"] = reverse("notebook:project", args=[p["pk"]])
            ret["projects"] = proj_ser
        return ret

    def post(self, req, obj, collection=None):
        form = RecordForm(req.POST)
        proj = Project.objects.get(pk=obj)
        col = None
        if collection:
            col = models.Collection.objects.get(pk=collection)
        if form.is_valid():
            obj = form.instance
            obj.user = req.user
            record = models.Record(
                project=proj, collection=col, user=req.user
            )
            record.save()
            obj.record = record
            obj.save()
            return JsonResponse({
                "status": True
            })
        else:
            return JsonResponse({
                "status": False,
                "form": ScreenxSerializer(form).get_result()
            })

    def put(self, req, obj):
        data = parse_request_data(req)
        rec = models.Record.objects.get(pk=obj)
        form = RecordForm(data)
        if form.is_valid():
            obj = form.instance
            obj.user = req.user
            obj.record = rec
            obj.save()
            return JsonResponse({
                "status": True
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
                fid = uuid.uuid4()
                while models.RecordFile.objects.filter(id=fid).count() > 0:
                    fid = uuid.uuid4()
                md5 = hashlib.md5(f.read()).hexdigest()
                f.seek(0)
                f = models.RecordFile(
                    id=fid,
                    file=File(f),
                    name=os.path.basename(f.name),
                    type=f.content_type,
                    md5=md5,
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
