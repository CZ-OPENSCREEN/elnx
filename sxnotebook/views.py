import io
import json
# import os
import base64
# from PIL import Image, ImageOps
from diff_match_patch import diff_match_patch

from django.http import (
    Http404, HttpResponseBadRequest, JsonResponse, HttpResponseNotAllowed, HttpResponse,
    HttpResponseNotFound
)

# from django.urls import reverse, reverse_lazy
from django.core.exceptions import PermissionDenied

from screenx.base import ScreenxView, Browse
from screenx.views_projects import ProjectBrowse
from screenx.models import Project  # , ProjectRole
from screenx.api.serializers import ProjectSerializer
from screenx.utils import parse_request_data
from screenx.forms import ScreenxSerializer

# from screenx import utils
from screenx.utils_projects import TABLE_FIELDS as TF

from .api.serializers import (
    RecordSerializer, CollectionSerializer, RecordVersionSerialzier, RecordFileSerializer
)
from . import models
from .utils import preview_xlsx, preview_csv, COLLECTION_FILEDS, RECORD_VERSION_FIELDS, tex2svg
from . import utils_db as dbutils
from .forms import RecordForm, MissingFile, NoChange


class NotebookBrowse(ProjectBrowse):
    # model = Project
    serializer = ProjectSerializer
    view_title = "Project notebooks"
    # app_namespace = "projects"
    # actions_links = PROJECT_ACTION_LINKS
    browse_include = ["roles", "tags", "financing_model", "status"]
    browse_include.append('notebook')

    browse_exclude = ["description"]

    detail_include = [
        "type", "status", "experiments", "financing_model",
        "external_ids", "funds", "roles", "children", "attachments",
        "notebook", "tags"
    ]
    add_redirect = True
    table = True

    table_fields = [
        TF["name"], TF["notebook"], TF["notebook_dates"], TF["screener"],
        Browse.tags_field, "created"
    ]
    # table_fields_exclude = ["description", "short_name"]
    on_page = 50

    # edit_class = ProjectEdit

    # filters = {
    #     "people": {
    #         "name": "people",
    #         "label": "Associated user",
    #         "type": "select",
    #         "model": "screenx.User",
    #         "modelAutocomplete": reverse_lazy("model-autocomplete"),
    #         "filter": lambda value, **kwargs: Project.objects.filter(
    #             projectrole__user_id__in=value,
    #         ).values_list(
    #             "pk", flat=True
    #         ),
    #     },
    # }

    # @classmethod
    # def get_ids(cls):
    #     res = cls.model.objects.filter(
    #         project_parent__isnull=True
    #     ).values_list("pk", flat=True).order_by("pk")
    #     return res

    # def get_prefilters(self):
    #     pre = [*self.prefilters]
    #     if self.request.user:
    #         pre.append({
    #             "name": "people",
    #             "value": {"value": [self.request.user.id]},
    #             "label": "My projects",
    #             "removable": True,
    #         })
    #     return pre


class NotebookView(ScreenxView):

    title = "Notebook"
    app = "notebook"

    def init_data(self):
        ret = super().init_data()
        rma = self.request.resolver_match.kwargs
        # if "project" in rma:
        try:
            proj, collection = dbutils.get_project_collection(rma)

            if "recid" in rma:
                recid = int(rma["recid"])
                ret["record"] = recid
                try:
                    collection = models.Collection.objects.get(record=recid)
                except models.Collection.DoesNotExist:
                    pass
                if (rma.get("version") or "latest") != "latest":
                    version_ord = int(rma["version"][1:]) - 1
                    ret['recordVersion'] = models.RecordVersion.objects.filter(
                        record_id=recid
                    ).values_list("pk", flat=True).order_by('created')[version_ord]
                else:
                    ret['recordVersion'] = models.RecordVersion.objects.values_list(
                        "pk", flat=True
                    ).get(
                        latest=True, record_id=recid
                    )

            ret["collectionCount"] = models.Collection.objects.filter(project=proj).count()
            ret["collectionId"] = collection.pk if collection else None
            collection.get_ancestors() if collection else None
            ret["collectionParents"] = CollectionSerializer(
                collection.get_ancestors(), many=True,
                allowed=COLLECTION_FILEDS
            ).data if collection else None

            ret["project"] = ProjectSerializer(proj, include=["roles"]).data
            ret["project"]["signed"] = dbutils.project_signed(proj)
            ret["project"]["edited"] = dbutils.project_last_rec(proj)

            ret["form"] = ScreenxSerializer(RecordForm()).get_result()
            contributor, supervisor = dbutils.project_permissions(self.request.user, proj)
            ret["supervisor"] = supervisor
            ret["contributor"] = contributor

            try:
                self._get_concept(proj, None)
                ret["hasConcept"] = True
            except models.RecordVersion.DoesNotExist:
                ret["hasConcept"] = False
        except Exception as e:
            if isinstance(e, Http404):
                raise
            ret["error"] = str(e)

        # else:
        #     roles = ProjectRole.Roles
        #     projs = Project.objects.filter(
        #         projectrole__user=self.request.user,
        #         projectrole__role__in=[roles.supervisor, roles.screener],

        #     ).distinct()

        #     proj_ser = ProjectSerializer(projs, many=True, include=["roles", "collections"]).data

        #     proj2records = utils.group_by(
        #         models.RecordVersion.objects.filter(
        #             record__project__in=projs, concept=False, latest=True
        #         ).values("record__project_id", "created").order_by("-created"),
        #         "record__project_id"
        #     )

        #     for p in proj_ser:
        #         p["notebook_url"] = reverse("notebook:project", args=[p["pk"]])
        #         p["record_count"] = len(proj2records.get(p["pk"], []))
        #         p["edited"] = (
        #             proj2records[p["pk"]][0]["created"] if p["record_count"] else None
        #         )
        #     ret["permissions"] = {
        #         "add": self.request.user.has_perm("screenx.add_project"),
        #         "edit": self.request.user.has_perm("screenx.change_project"),
        #     }
        #     ret["projects"] = proj_ser

        return ret

    def set_files(self, rv, data, extra):
        files = data.getlist("file")
        for f in extra:
            files.append(f.pk)
        rv2f = models.RecordVersion.files.through
        old_files = set(rv2f.objects.filter(
            recordversion=rv
        ).values_list("recordfile__pk", flat=True))
        fobjs = []
        if files:
            fobjs = models.RecordFile.objects.filter(id__in=files)
        rv.files.set(fobjs)
        deleted = old_files - set(files)
        dbutils.clean_files(deleted)

    def _get_concept(self, project, collection):
        return models.RecordVersion.objects.select_related("record").get(
            record__project=project, record__collection=collection, record__concept=True,
            user=self.request.user, concept=True
        )

    def delete(self, req, **kwargs):
        col = None
        try:
            rec = None
            if "record" in kwargs:
                rv = models.RecordVersion.objects.select_related("record__collection").get(
                    record_id=kwargs["record"], concept=True, user=req.user
                )
                col = rv.record.collection
                # rv.delete()
            else:
                proj, col = dbutils.get_project_collection(kwargs)
                rv = self._get_concept(proj, col)
                rec = rv.record
            dbutils.perm_check(req.user, rv.record.project)
            files = set(rv.files.all().values_list("pk", flat=True))
            rv.delete()
            if rec:
                rec.delete()
            dbutils.clean_files(files)
        except models.RecordVersion.DoesNotExist:
            pass
        ret = {
            "status": True,
        }
        if col:
            ret["collection"] = CollectionSerializer(col, allowed=COLLECTION_FILEDS).data
        return JsonResponse(ret)

    def post(self, req, project, collection=None):
        proj = Project.objects.get(pk=project)
        dbutils.perm_check(req.user, proj)
        col = None
        if collection:
            col = models.Collection.objects.get(pk=collection)
        # c_rv = c_rec = None
        c_rv = None
        try:
            c_rv = self._get_concept(proj, col)
            # c_rec = c_rv.record
        except models.RecordVersion.DoesNotExist:
            pass
        concept = bool(req.POST.get("concept"))
        form = RecordForm(req.POST, concept=concept, instance=c_rv if concept else None)
        if form.is_valid():
            files = set(req.POST.getlist("file"))
            try:
                obj = form.save(proj, col, files, req.user, c_rv)
            except MissingFile:
                return JsonResponse({
                    "status": False,
                    "message": (
                        "It appears that there is some image in text that "
                        "is not in attachments, that should not happen!"
                    ),
                })
            self.set_files(obj, req.POST, form.extra_files)

            ret = {
                "status": True,
                "extra_files": RecordFileSerializer(
                    form.extra_files, many=True, include=["thumbnails"]
                ).data
            }
            if concept:
                ret["concept"] = RecordVersionSerialzier(obj, include=RECORD_VERSION_FIELDS).data
            else:
                ret["object"] = RecordSerializer(
                    obj.record, include=["latest", "has_concept"]
                ).data
                ret["edited"] = dbutils.project_last_rec(proj)
                if col:
                    ret["collection"] = CollectionSerializer(col, allowed=COLLECTION_FILEDS).data
            return JsonResponse(ret)
        else:
            return JsonResponse({
                "status": False,
                "form": ScreenxSerializer(form).get_result()
            })

    def put(self, req, record):
        data, files = parse_request_data(req)
        rec = models.Record.objects.get(pk=record)
        dbutils.perm_check(req.user, rec.project)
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
            files = set(data.getlist("file"))
            try:
                obj = form.update(rec, files, req.user, c_rv)
            except MissingFile:
                return JsonResponse({
                    "status": False,
                    "message": (
                        "It appears that there is some image in text that "
                        "is not in attachments, that should not happen!"
                    ),
                })
            except NoChange:
                return JsonResponse({
                    "status": False,
                    "message": "No change detected",
                    "type": "info",
                })

            self.set_files(obj, data, form.extra_files)

            ret = {
                "status": True,
                "extra_files": RecordFileSerializer(
                    form.extra_files, many=True, include=["thumbnails"]
                ).data
            }
            if concept:
                ret["concept"] = RecordVersionSerialzier(obj, include=RECORD_VERSION_FIELDS).data
            else:
                ret["object"] = RecordSerializer(rec, include=["latest", "has_concept"]).data
                ret["edited"] = dbutils.project_last_rec(rec.project)
            if rec.collection:
                ret["collection"] = CollectionSerializer(
                    rec.collection, allowed=COLLECTION_FILEDS
                ).data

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
            return HttpResponseNotAllowed(["POST"])

        files = []
        if req.FILES and "files" in req.FILES:
            files = req.FILES.getlist("files")
        elif "drawing" in req.POST:
            bio = io.BytesIO(req.POST["drawing"].encode('utf-8'))
            bio.name = req.POST.get("name") or "drawing.svg"
            bio.content_type = "image/svg+xml"
            files.append(bio)
        elif req.FILES and "image" in req.FILES:
            f = req.FILES.get("image")
            f.name = "image.png"
            if "json" in req.POST:
                f.json_data = req.POST["json"]
            files.append(f)
            # bio.content_type = "image/png"

        # if req.FILES and "files" in req.FILES:
        for f in files:
            rf = dbutils.save_file(f)
            res.append(RecordFileSerializer(rf, include=["thumbnails"]).data)

        if res:
            return JsonResponse({
                "files": res
            })
        return HttpResponseBadRequest()

    @classmethod
    def record_versions(cls, req, record):
        res = models.RecordVersion.objects.filter(
            record_id=record, latest=False, concept=False
        ).values_list(
            "pk", "created", "user__first_name", "user__last_name", "user__username"
        ).order_by("created")

        def user_name(fn, ln, un):
            return f"{fn} {ln}".strip() or un
            # if ln:
            #     n = [ln]
            #     if fn:
            #         n.insert(0, fn)
            # else:
            #     n = [un]
            # return " ".join(n)

        return JsonResponse({
            "results": [{
                "id": pk, "created": c.isoformat(), "user": user_name(ufn, uln, uun)
            } for pk, c, ufn, uln, uun in res],
        })

    @classmethod
    def get_version(cls, req, version):
        rv = models.RecordVersion.objects.get(pk=version)
        if rv.text.startswith("@@"):  # is diff, we gotta recreate the record
            try:
                rvs = models.RecordVersion.objects.filter(
                    record_id=rv.record_id, created__gt=rv.created, concept=False
                ).order_by("-created")
                if not rvs[0].latest:
                    raise Exception("Whoops")
                text = rvs[0].text
                dmp = diff_match_patch()
                for r in [*rvs[1:], rv]:
                    text, _ = dmp.patch_apply(dmp.patch_fromText(r.text), text)
                rv.text = text
            except ValueError:
                print("ERROR in parsing diff")
        return JsonResponse({
            "object": RecordVersionSerialzier(rv, include=RECORD_VERSION_FIELDS).data
        })

    @classmethod
    def get_version_ord(cls, req, version):
        version = models.RecordVersion.objects.get(pk=version)

        return JsonResponse({
            "ord": models.RecordVersion.objects.filter(
                record_id=version.record_id, created__lt=version.created, concept=False
            ).count() + 1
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
                ), include=RECORD_VERSION_FIELDS
            ).data
        except Exception:
            pass

        return JsonResponse({
            "result": ret,
        })

    @classmethod
    def get_file(self, req, fid, type=None):
        try:
            obj = models.RecordFile.objects.get(id=fid)
        except models.RecordFile.DoesNotExist:
            return HttpResponseNotFound()
        content_type = obj.type
        if type:
            if type == "json":
                content_type = "application/json"
                f = open(f"{obj.file.path}_json", "r")
            else:
                content_type = "image/png"
                f = open(f"{obj.file.path}_tn_{type}", "rb")
            # if obj.type == "image/svg+xml":
        else:
            f = obj.file
        resp = HttpResponse(f.read())
        resp["Content-Type"] = content_type
        resp["Content-Disposition"] = f"inline; filename={obj.name}"
        return resp

    # @classmethod
    # def image_info(self, req, fid, type="full"):
    #     obj = models.RecordFile.objects.get(id=fid)
    #     f = None
    #     if type and type != 'full':
    #         tnp = f"{obj.file.path}_tn_{type}"
    #         if os.path.exists(tnp):
    #             f = open(tnp, "rb")
    #     if f is None:
    #         f = obj.file
    #     img = ImageOps.exif_transpose(Image.open(f))
    #     return JsonResponse({
    #         "width": img.width,
    #         "height": img.height,
    #     })

    @classmethod
    def sign(cls, req):
        allowed_methods = ["GET", "POST"]
        if req.method not in allowed_methods:
            return HttpResponseNotAllowed(["POST", "GET"])
        user = req.user
        proj, coll = dbutils.get_project_collection(
            req.GET if req.method == "GET" else req.POST
        )
        cls.perm_check(user, proj, "supervisor")
        if req.method == "GET":
            cls.perm_check(user, proj)
            return JsonResponse({
                "count": dbutils.get_unsigned(proj, coll).count(),
            })
        elif req.method == "POST":
            cls.perm_check(user, proj)
            try:
                recid = int(req.POST.get("record"))
                obj, count = dbutils.sign_records(proj, coll, req, recid)
                return JsonResponse({
                    "status": True,
                    # "reload": res is True,
                    "signed": dbutils.project_signed(proj),
                    "count": count,
                    "object": RecordVersionSerialzier(
                        obj, include=RECORD_VERSION_FIELDS
                    ).data if obj else None
                    # **(
                    #     {} if res is True else {
                    #     }
                    # )
                })
            except Exception:
                return HttpResponseBadRequest()

    @classmethod
    def perm_check(cls, user, project, ptype="contributor"):
        if not dbutils.project_permissions(user, project)[1 if ptype == "supervisor" else 0]:
            raise PermissionDenied()

    @classmethod
    def preview_xlsx(cls, req, file, sheet=None):
        fobj = models.RecordFile.objects.get(pk=file)
        if fobj.type == "text/csv":
            res = preview_csv(fobj)
        else:
            res = preview_xlsx(fobj, sheet)
        return JsonResponse(res)

    @classmethod
    def search(cls, req):
        proj, col = dbutils.get_project_collection(req.GET)
        return JsonResponse({
            "result": dbutils.search(proj, req.GET.get("q"), col)
        })

    @classmethod
    def import_file(cls, req):
        if req.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        try:
            if "file" not in req.FILES:
                return JsonResponse({
                    "status": False,
                    "message": f"File not given",
                })
            f = req.FILES["file"]
            im = dbutils.ImportMHTML(f)
            content, files = im.import_all()
            # content, files = dbutils.importMHTML(f)

            return JsonResponse({
                "status": True,
                "values": {
                    "text": content,
                    "files": RecordFileSerializer(files, many=True, include=["thumbnails"]).data,
                }
            })
        except Exception as e:
            return JsonResponse({
                "status": False,
                "message": f"Error in parsing file {f.name}: {str(e)}",
            })

    @classmethod
    def get_record_ids(cls, req, **kwargs):
        proj, col = dbutils.get_project_collection(kwargs)
        fltr = {
            "project": proj,
            "concept": False
        }
        if col:
            fltr["collection"] = col
        ids = models.Record.objects.filter(**fltr).order_by(
            "-created", "-pk"
        ).values_list("pk", flat=True)
        return JsonResponse({
            "ids": list(ids),
        })

    @classmethod
    def get_records(cls, req, **kwargs):
        proj, col = dbutils.get_project_collection(kwargs)
        fltr = {
            "project": proj,
            "concept": False
        }
        if col:
            fltr["collection"] = col

        ids = [int(i) for i in req.GET.getlist("ids[]")]
        fltr["pk__in"] = ids

        id2idx = {rid: idx for idx, rid in enumerate(ids)}

        records = list(models.Record.objects.filter(**fltr))
        records.sort(key=lambda r: id2idx[r.id])

        return JsonResponse({
            "results": RecordSerializer(
                records, include=["latest", "has_concept"], many=True
            ).data
        })

    @classmethod
    def move_records(cls, req):
        if not req.method == "POST":
            return HttpResponseNotAllowed(["POST"])
        proj, collection = dbutils.get_project_collection(req.POST)
        cls.perm_check(req.user, proj)
        ids = json.loads(req.POST.get("ids") or "[]")
        recs = models.Record.objects.filter(pk__in=ids)
        if recs.count() != len(ids):
            return JsonResponse({
                "status": False,
                "message": "Some records were not found"
            })
        recs.update(collection=collection)
        return JsonResponse({
            "status": True,
        })

    @classmethod
    def tex(cls, req, tex):
        tex_val = base64.b64decode(tex).decode('utf-8')
        if req.method == "GET":
            ret = HttpResponse(tex2svg(tex_val))
            ret["Content-Type"] = "image/svg+xml"
            return ret
        elif req.method == "POST":
            return JsonResponse({
                "tex": tex_val,
            })
        return HttpResponseNotAllowed(["GET", "POST"])

    @classmethod
    def sanitize_html(cls, req):
        if not req.method == "POST":
            return HttpResponseNotAllowed(["POST"])
        res = dbutils.sanitize_html(req, req.POST.get("html"))
        return JsonResponse({
            "html": res["html"],
            "files": RecordFileSerializer(
                res["files"], many=True, include=["thumbnails"]
            ).data if res["files"] else []
        })
