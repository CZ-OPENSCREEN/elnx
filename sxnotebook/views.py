import uuid
import hashlib
import os
import io
import re
# import json
from PIL import Image, ImageOps
import cairosvg

from django.http import (
    Http404, HttpResponseBadRequest, JsonResponse, HttpResponseNotAllowed, HttpResponse
)
from django.urls import reverse
from django.core.files import File
from django.core.exceptions import PermissionDenied
from django.utils import timezone
from django.contrib.messages import success, warning

from screenx.base import ScreenxView
from screenx.models import Project, ProjectRole
from screenx.api.serializers import ProjectSerializer
from screenx.utils import parse_request_data
from screenx.forms import ScreenxSerializer

from screenx import utils
from .api.serializers import (
    RecordSerializer, CollectionSerializer, RecordVersionSerialzier, RecordFileSerializer
)
from . import models
from .forms import RecordForm


class NotebookView(ScreenxView):

    title = "Notebook"
    app = "notebook"

    @classmethod
    def get_objects(cls, kwargs):
        try:
            proj = Project.objects.get(pk=kwargs["project"])
            collection = None
            if "collection" in kwargs:
                collection = models.Collection.objects.get(
                    pk=kwargs["collection"], project=proj
                )
            elif "collection-slug" in kwargs:
                collection = models.Collection.objects.get(
                    slug=kwargs["collection-slug"], project=proj
                )
            return proj, collection
        except (Project.DoesNotExist, models.Collection.DoesNotExist):
            raise Http404

    @classmethod
    def is_project_supervisor(self, user, project):
        return ProjectRole.objects.filter(
            project=project, role=ProjectRole.Roles.supervisor, user=user
        ).count() > 0

    def init_data(self):
        ret = super().init_data()
        rma = self.request.resolver_match.kwargs
        if "project" in rma:
            try:
                proj, collection = self.get_objects(rma)

                ret["collection"] = CollectionSerializer(collection).data if collection else None

                records = models.Record.objects.filter(
                    project=proj,
                    concept=False,
                ).order_by("-created")

                if collection is not None:
                    records = records.filter(collection=collection)

                ret["initRecords"] = RecordSerializer(
                    records, include=["latest", "has_concept"], many=True
                ).data

                signed = models.RecordVersion.objects.filter(
                    record__in=records, signed_time__isnull=False
                ).order_by("-signed_time")[:1]

                ret["collections"] = CollectionSerializer(
                    models.Collection.objects.filter(
                        project=proj,
                        parent=collection
                    ), many=True, include=["summary"]
                ).data

                ret["project"] = ProjectSerializer(proj, include=["roles"]).data
                ret["project"]["signed"] = signed[0].signed_time if len(signed) else None
                ret["project"]["edited"] = (
                    ret["initRecords"][0]["created"]
                    if len(ret["initRecords"]) else None
                )
                ret["form"] = ScreenxSerializer(RecordForm()).get_result()
                ret["supervisor"] = self.is_project_supervisor(self.request.user, proj)
                try:
                    self._get_concept(proj, collection)
                    ret["hasConcept"] = True
                except models.RecordVersion.DoesNotExist:
                    ret["hasConcept"] = False
            except Exception as e:
                if isinstance(e, Http404):
                    raise
                ret["error"] = str(e)

        else:
            roles = ProjectRole.Roles
            projs = Project.objects.filter(
                projectrole__user=self.request.user,
                projectrole__role__in=[roles.supervisor, roles.screener],

            ).distinct()

            proj_ser = ProjectSerializer(projs, many=True, include=["roles", "collections"]).data

            proj2records = utils.group_by(
                models.RecordVersion.objects.filter(
                    record__project__in=projs, concept=False, latest=True
                ).values("record__project_id", "created").order_by("-created"),
                "record__project_id"
            )

            for p in proj_ser:
                p["notebook_url"] = reverse("notebook:project", args=[p["pk"]])
                p["record_count"] = len(proj2records.get(p["pk"], []))
                p["edited"] = (
                    proj2records[p["pk"]][0]["created"] if p["record_count"] else None
                )

            ret["projects"] = proj_ser

        return ret

    def set_files(self, rv, data):
        files = data.getlist("file")
        if files:
            fobjs = models.RecordFile.objects.filter(id__in=files)
            rv.files.set(fobjs)

    def _get_concept(self, project, collection):
        return models.RecordVersion.objects.select_related("record").get(
            record__project=project, record__collection=collection, record__concept=True,
            user=self.request.user, concept=True
        )

    def delete(self, req, **kwargs):
        try:
            if "record" in kwargs:
                models.RecordVersion.objects.get(
                    record_id=kwargs["record"], concept=True, user=req.user
                ).delete()
            else:
                proj, col = self.get_objects(kwargs)
                rv = self._get_concept(proj, col)
                rec = rv.record
                rv.delete()
                rec.delete()
        except models.RecordVersion.DoesNotExist:
            pass
        return JsonResponse({
            "status": True,
        })

    def post(self, req, project, collection=None):
        proj = Project.objects.get(pk=project)
        col = None
        if collection:
            col = models.Collection.objects.get(pk=collection)
        c_rv = c_rec = None
        try:
            c_rv = self._get_concept(proj, col)
            c_rec = c_rv.record
        except models.RecordVersion.DoesNotExist:
            pass
        concept = bool(req.POST.get("concept"))
        form = RecordForm(req.POST, concept=concept, instance=c_rv if concept else None)
        if form.is_valid():
            obj = form.instance
            obj.user = req.user
            if concept:
                obj.concept = True
                obj.modified = timezone.now()

            if concept and c_rec:
                record = c_rec
            else:
                record = models.Record(
                    project=proj, collection=col, user=req.user, concept=concept
                )
            record.save()
            obj.record = record
            obj.save()
            self.set_files(obj, req.POST)

            ret = {"status": True}
            if concept:
                ret["concept"] = RecordVersionSerialzier(obj, include=["files", "signed_by"]).data
            else:
                ret["object"] = RecordSerializer(record, include=["latest", "has_concept"]).data
            if not concept and c_rec:
                c_rv.delete()
                c_rec.delete()
            return JsonResponse(ret)
        else:
            return JsonResponse({
                "status": False,
                "form": ScreenxSerializer(form).get_result()
            })

    def put(self, req, record):
        data, files = parse_request_data(req)
        rec = models.Record.objects.get(pk=record)
        concept = bool(data.get("concept"))
        c_rv = None
        try:
            c_rv = models.RecordVersion.objects.get(
                record=rec, user=req.user, concept=True
            )
        except models.RecordVersion.DoesNotExist:
            pass
        form = RecordForm(data, concept=concept, instance=c_rv if concept else None)
        if form.is_valid():
            obj = form.instance
            obj.user = req.user
            obj.record = rec
            if concept:
                obj.concept = True
                obj.modified = timezone.now()
            obj.save()
            self.set_files(obj, data)
            if not concept and c_rv:
                c_rv.delete()

            ret = {"status": True}
            if concept:
                ret["concept"] = RecordVersionSerialzier(obj, include=["files", "signed_by"]).data
            else:
                ret["object"] = RecordSerializer(rec, include=["latest", "has_concept"]).data
            return JsonResponse(ret)
        else:
            return JsonResponse({
                "status": False,
                "form": ScreenxSerializer(form).get_result()
            })

    @classmethod
    def upload_file(cls, req):
        res = []
        if req.method != "POST":
            return HttpResponseNotAllowed()

        files = []
        if req.FILES and "files" in req.FILES:
            files = req.FILES.getlist("files")
        elif "drawing" in req.POST:
            bio = io.BytesIO(req.POST["drawing"].encode('utf-8'))
            bio.name = req.POST.get("name") or "drawing.svg"
            bio.content_type = "image/svg+xml"
            files.append(bio)

        # if req.FILES and "files" in req.FILES:
        for f in files:
            fid = str(uuid.uuid4())
            while models.RecordFile.objects.filter(id=fid).count() > 0:
                fid = str(uuid.uuid4())
            md5 = hashlib.md5(f.read()).hexdigest()
            try:
                rf = models.RecordFile.objects.get(md5hash=md5, type=f.content_type)
            except models.RecordFile.DoesNotExist:
                f.seek(0)
                rf = models.RecordFile(
                    id=fid,
                    file=File(f),
                    name=os.path.basename(f.name),
                    type=f.content_type,
                    md5hash=md5,
                )
                rf.save()
                ftype, fsubtype = f.content_type.split("/")
                if ftype == "image":
                    if fsubtype == "svg+xml":
                        f.seek(0)
                        bs = f.read()
                        # re.findall("""href=(["']).*$1""")
                        for w, n in [(600, "tn_large"), (120, "tn_small")]:
                            tn = cairosvg.svg2png(bytestring=bs, output_width=w)
                            with open(f"{rf.file.path}_{n}", "wb") as w:
                                w.write(tn)
                    else:
                        f.seek(0)
                        img = Image.open(f)
                        fmt = img.format
                        img = ImageOps.exif_transpose(img)

                        for w, n in [(600, "tn_large"), (120, "tn_small")]:
                            if img.width > w:
                                tn_img = img.resize(
                                    (
                                        w,
                                        int(img.height * (w / img.width))
                                    ),
                                    Image.ANTIALIAS
                                )
                                tn_img.save(f"{rf.file.path}_{n}", fmt)

            res.append(RecordFileSerializer(rf, include=["thumbnails"]).data)

        if res:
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

        return HttpResponseNotAllowed()

    @classmethod
    def record_versions(cls, req, record):
        res = models.RecordVersion.objects.filter(
            record_id=record, latest=False, concept=False
        ).values_list(
            "pk", "created", "user__first_name", "user__last_name", "user__username"
        ).order_by("created")

        def user_name(fn, ln, un):
            if ln:
                n = [ln]
                if fn:
                    n.insert(0, fn)
            else:
                n = [un]
            return " ".join(n)

        return JsonResponse({
            "results": [{
                "id": pk, "created": c.isoformat(), "user": user_name(ufn, uln, uun)
            } for pk, c, ufn, uln, uun in res],
        })

    @classmethod
    def get_version(cls, req, version):
        return JsonResponse({
            "object": RecordVersionSerialzier(
                models.RecordVersion.objects.get(pk=version), include=["files", "signed_by"]
            ).data
        })

    @classmethod
    def get_concept(cls, req):
        data = req.GET
        recid = data.get("record")
        lookup = {}
        if recid:
            lookup["record__id"] = recid
        else:
            proj_id = data.get("project")
            coll_id = data.get("collection")
            lookup["record__project_id"] = proj_id
            lookup["record__collection_id"] = coll_id
            lookup["record__concept"] = True

        ret = None
        try:
            ret = RecordVersionSerialzier(
                models.RecordVersion.objects.get(
                    concept=True, user=req.user, **lookup
                ), include=["files", "signed_by"]
            ).data
        except Exception as e:
            print(e)
            pass

        return JsonResponse({
            "result": ret,
        })

    @classmethod
    def get_file(self, req, fid, type=None):
        obj = models.RecordFile.objects.get(id=fid)
        content_type = obj.type
        if type:
            f = open(f"{obj.file.path}_tn_{type}", "rb")
            if obj.type == "image/svg+xml":
                content_type = "image/png"
        else:
            f = obj.file
        resp = HttpResponse(f.read())
        resp["Content-Type"] = content_type
        resp["Content-Disposition"] = f"inline; filename={obj.name}"
        return resp

    @classmethod
    def image_info(self, req, fid, type="full"):
        obj = models.RecordFile.objects.get(id=fid)
        if type and type != 'full':
            f = open(f"{obj.file.path}_tn_{type}", "rb")
        else:
            f = obj.file
        img = ImageOps.exif_transpose(Image.open(f))
        return JsonResponse({
            "width": img.width,
            "height": img.height,
        })

    @classmethod
    def sign(cls, req):
        user = req.user
        if req.method == "GET":
            proj, coll = cls.get_objects(req.GET)
            cls.sign_check(user, proj)
            return JsonResponse({
                "count": cls.get_unsigned(proj, coll).count()
            })
        elif req.method == "POST":
            proj, coll = cls.get_objects(req.POST)
            cls.sign_check(user, proj)
            try:
                recid = int(req.POST.get("record"))
                if recid < 0:
                    recs = cls.get_unsigned(proj, coll)
                    count = recs.count()
                    if count > 0:
                        recs.update(signed_time=timezone.now(), signed_by=req.user)
                        success(req, f"Signed {count} record(s)")
                    else:
                        warning(req, "Nothing to sign")
                    return JsonResponse({"status": True, "reload": True})

                else:
                    try:
                        rec = models.RecordVersion.objects.get(latest=True, record_id=recid)
                        rec.signed_time = timezone.now()
                        rec.signed_by = req.user
                        rec.save()
                        return JsonResponse({
                            "status": True,
                            "object": RecordVersionSerialzier(
                                rec, include=["files", "signed_by"]
                            ).data
                        })

                    except models.RecordVersion.DoesNotExist:
                        return HttpResponseBadRequest()
            except ValueError:
                return HttpResponseBadRequest()
        else:
            return HttpResponseNotAllowed()

    @classmethod
    def sign_check(cls, user, project):
        if not cls.is_project_supervisor(user, project):
            raise PermissionDenied()

    @classmethod
    def get_unsigned(cls, project, collection):
        return models.RecordVersion.objects.filter(
            latest=True, concept=False, record__project=project, record__collection=collection,
            signed_time__isnull=True
        )
