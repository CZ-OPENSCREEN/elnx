from screenx.base import BrowseTableFieldDict
import io
import json
import logging
import os
import base64
import shutil
import tempfile
import time
import re
from typing import Iterable
import uuid
import datetime
# import requests

# import zipfile
# from PIL import Image, ImageOps
from diff_match_patch import diff_match_patch
from collections import defaultdict, OrderedDict
from html_diff import diff as html_diff

from django.http import (
    Http404, HttpRequest, HttpResponseBadRequest, JsonResponse, HttpResponseNotAllowed, HttpResponse,
    HttpResponseForbidden, HttpResponseNotFound
)
from django.core.exceptions import PermissionDenied, ValidationError  # , MulltipleObjectsReturned
from django.core import signing
from django.utils import timezone  # , decorators
from django.db.models import Model, Q, Max, Count
from django.db import transaction
from django.urls import reverse
from django.conf import settings
from django.utils import timezone as timzone

from django_utils.middleware import get_current_request

# from screenx import export
from screenx.base import ScreenxView, Browse
from screenx.views_projects import ProjectBrowse
from screenx.models import Project, User
from screenx.api.serializers import ProjectSerializer
from screenx.utils import maybe_safe_return_file, parse_request_data
from screenx.file_utils import join_path, sanitize_filename
from screenx.utils_user_data import validate_orcid
from screenx.forms import ScreenxSerializer
from screenx import export
from screenx.html_sanitization import SANITIZER

from sxmetadata.edit import MetadataEditBase

from screenx.utils_projects import TABLE_FIELDS as TF

from .api.serializers import (
    RecordSerializer, CollectionSerializer, RecordVersionSerializer, RecordFileSerializer,
    collection_summary, has_concept,
)
from . import models  # , export as n_export
from .utils import (
    preview_xlsx, preview_csv, COLLECTION_FILEDS, RECORD_VERSION_FIELDS, RECORD_FIELDS,
    tex2svg, libre_convert  # , convert_videos
)
from . import utils_db as dbutils
from .forms import RecordForm, MissingFile, NoChange
from .tasks import archive_notebooks, export_name, notebook_videos, publish_to_zenodo_task
from .constants import (
    ZENODO_UPLOAD_TYPES, ZENODO_ACCESS_RIGHTS, ZENODO_PUBLICATION_TYPES,
    ZENODO_IMAGE_TYPES, ZENODO_EXTRA_METADATA
)

logger = logging.getLogger(__name__)


# class NotebookEdit(ProjectBrowse.edit_class):
#     def success_url(self, obj):
#         return reverse("notebook:project", args=(obj.pk,))


def _filter_project_eln_mod(filters):
    return Project.objects.annotate(
        eln_modified=Max(
            "record__recordversion__created",
            filter=Q(record__recordversion__latest=True)
        )
    ).filter(**filters).order_by("eln_modified").values_list(
        "pk", flat=True
    )


def filter_project_eln_mod(date=None, date2=None, mode="exact"):
    if date:
        params = ProjectBrowse.process_attr_date(date, date2, mode)
        nf = ProjectBrowse.num_filter("eln_modified", *params)
        return _filter_project_eln_mod(nf)
    return None


def sort_project_eln_mod(**_):
    return list(_filter_project_eln_mod({"eln_modified__isnull": False}))


class NotebookExport(export.ExportFormat):

    async_export = True

    def format(self, obj, batch_idx, batches, object_idx=None, objects=None):
        pass

    def get_async(self):
        ids = list(self.ids)
        req = get_current_request()

        ar = archive_notebooks.delay(
            ids,
            # req.build_absolute_uri(r"/task-download/__task_id__/__name__"),
            req.build_absolute_uri(reverse("notebook:project", args=(9999,))),
            self.name,
        )

        return {
            "async": ar.id,
            "name": export_name(ids, self.extension),
        }

    name = "zip"
    label = "Export zip"
    extension = ".zip"
    streaming = False
    join = "\n"
    content_type = "application/zip"


class ELNFormatExport(NotebookExport):
    name = "eln"
    label = "Export ELN"
    extension = ".eln"


notebook_dates: BrowseTableFieldDict = {
    "label": "ELN MODIFIED / SIGNED",
    "name": "notebook_dates",
    "component": "NotebookDatesField",
}


class NotebookBrowse(ProjectBrowse):
    exports = OrderedDict()  # ProjectBrowse.exports.copy()
    exports["zip"] = NotebookExport
    exports["eln"] = ELNFormatExport
    view_title = "Project notebooks"
    browse_include = [
        "roles", "tags", "financing_model", "status", "notebook", "user_can_edit", "user_groups",
    ]
    app_namespace = "notebooks"
    module = "sxnotebook"
    batch_edit_enabled = False

    browse_exclude = ["description"]

    detail_include = [
        "type", "status", "experiments", "financing_model",
        "external_ids", "funds", "roles", "children", "attachments",
        "notebook", "tags", "created_by", "user_can_edit",
    ]
    add_redirect = True
    table = True

    table_fields = [
        TF["name"], notebook_dates, TF["screener"],
        Browse.tags_field, "created"
    ]
    on_page = 50

    filters = {
        **ProjectBrowse.filters,
        "notebook_dates": {
            "name": "notebook_dates",
            "label": "ELN modified",
            "type": "date",
            "filter": filter_project_eln_mod,
            "sortable": True,
            "sort": sort_project_eln_mod,
        }
    }

    def browse_cfg(self):
        ret = super().browse_cfg()
        ret["recordLockDuration"] = settings.NOTEBOOK_RECORD_LOCK_DURATION
        return ret

    # actions_links = [
    #     (
    #         "Record templates",
    #         {
    #             "name": "templates",
    #             # "permission": lambda user: UserToGroup.objects.filter(
    #             #     admin=True, user=user
    #             # ).count() > 1
    #         },
    #         "fa fa-copy",
    #     )
    # ]

    # def export(self):
    #     req = self.request
    #     data = req.POST or req.GET
    #     frm = data.get("format", "zip")
    #     if frm != "zip":
    #         return super().export(req)
    #     ids = self.export_ids(data)
    #     export_cls = self.exports.get(frm)()

    #     zip_io = io.BytesIO()
    #     with zipfile.ZipFile(zip_io, mode='w', compression=zipfile.ZIP_DEFLATED) as backup_zip:
    #         for project in Project.objects.filter(id__in=ids):
    #             export_cls.write2zip(backup_zip, project)
    #     response = HttpResponse(zip_io.getvalue(), content_type='application/x-zip-compressed')
    #     response['Content-Disposition'] = 'attachment; filename=%s' % 'notebook_export' + ".zip"
    #     response['Content-Length'] = zip_io.tell()
    #     return response


def project_summary(project_id: int):
    return {
        "summary": collection_summary(project_id).get(None),
        "has_concept": has_concept(project_id)[None],
    }


class OldConceptError(Exception):
    pass


class RecSavedError(Exception):
    pass


# @decorators.method_decorator(tranon_atomic_requests, name="get_file")
class NotebookView(ScreenxView, MetadataEditBase):

    title = "Notebook"
    app = "notebook"

    def dispatch(self, request: HttpRequest, *args, **kwargs):
        if getattr(settings, "URLS_SECURED", True):
            if not request.user.has_perm("screenx.view_project"):
                raise PermissionDenied()
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ret = super().get_context_data(**kwargs)
        pid = kwargs["project"]
        try:
            name = Project.objects.values_list("name", flat=True).get(pk=pid)
        except Project.DoesNotExist as e:
            raise Http404 from e

        ret["title"] = f"{pid}: {name} {ret['title']}"
        return ret

    def init_data(self, *args, **kwargs):
        ret = super().init_data()
        rma = self.request.resolver_match.kwargs
        # if "project" in rma:
        try:
            proj, collection = dbutils.get_project_collection(rma)

            if "recid" in rma:
                recid = int(rma["recid"])
                ret["record"] = recid
                collection = models.Collection.objects.filter(record=recid).first() or collection
                if (rma.get("version") or "latest") != "latest":
                    version_ord = int(rma["version"][1:]) - 1
                    ret['recordVersion'] = models.RecordVersion.objects.filter(
                        record_id=recid
                    ).values_list("pk", flat=True).order_by('created')[version_ord]
                else:
                    ret['recordVersion'] = True
                    # ret['recordVersion'] = models.RecordVersion.objects.values_list(
                    #     "pk", flat=True
                    # ).get(
                    #     latest=True, record_id=recid
                    # )

            ret["collectionId"] = collection.pk if collection and not collection.is_root_node() else None

            ret["project"] = ProjectSerializer(
                proj, include=["roles", "children", "project_parent"]
            ).data
            ret["project"]["signed"] = dbutils.project_signed(proj)
            ret["project"]["edited"] = dbutils.project_last_rec(proj)

            ret["form"] = ScreenxSerializer(RecordForm()).get_result()
            contributor, supervisor = dbutils.project_permissions(self.request.user, proj)
            ret["supervisor"] = supervisor
            ret["contributor"] = contributor
            ret["ffmpeg"] = shutil.which("ffmpeg") is not None
            ret["recordLockDuration"] = settings.NOTEBOOK_RECORD_LOCK_DURATION
            ret["zenodoExport"] = getattr(settings, "ZENODO_API", None) is not None
            # ret["metadataTemplates"] = self.get_metadata_templates(model=models.RecordVersion)

        except Exception as e:
            if isinstance(e, Http404):
                raise
            logger.warning("init_data failed", exc_info=True)
            ret["error"] = str(e)

        return ret

    @classmethod
    def record_form(cls, req):
        return JsonResponse({
            "form": ScreenxSerializer(RecordForm()).get_result()
        })

    def set_files(self, rv: models.RecordVersion, data, extra: Iterable[models.RecordFile]):
        files = data.getlist("file")
        for f in extra:
            files.append(f.pk)
        dbutils.set_files(rv, files)

    @classmethod
    def _lookup_field(cls, field, value):
        if isinstance(value, Model):
            return field
        else:
            return f"{field}_id"

    @classmethod
    def _get_concept_cls(
        cls, project=None, collection=None, record=None, user=None, select_related=None,
        request=None
    ):
        lookup = {
            "concept": True,
        }
        if record:  # version concept
            lookup[
                cls._lookup_field("record", record)
            ] = record
        else:  # new record concept
            lookup["user"] = user or request.user
            lookup[f"record__{cls._lookup_field('project', project)}"] = project
            if project and not collection:
                try:
                    collection = models.Collection.objects.values_list(
                        "pk", flat=True
                    ).get(project_id=project, level=0)
                except models.Collection.DoesNotExist:
                    return None
            lookup[f"record__{cls._lookup_field('collection', collection)}"] = collection
            lookup["record__concept"] = True
            if not select_related:
                select_related = ["record"]
        q = models.RecordVersion.objects.all()
        if select_related:
            q = q.select_related(*select_related)
        try:
            return q.get(**lookup)
        except models.RecordVersion.DoesNotExist:
            return None
        except models.RecordVersion.MultipleObjectsReturned:
            # fallback method, should not happen, but just to be sure
            if record is None:
                logger.warning("Multiple concepts detected, running fallback...")
                recs = set[models.Record]()
                versions = set[models.RecordVersion]()
                rec2versions = defaultdict[models.Record, set[models.RecordVersion]](set)
                for v in q.filter(**lookup):
                    versions.add(v)
                    recs.add(v.record)
                    rec2versions[v.record].add(v)
                recs = list(recs)
                recs.sort(key=lambda r: r.created)
                rec_keep = recs[0]
                keep_version = sorted(list(rec2versions[rec_keep]), key=lambda v: v.created)[0]
                for v in versions:
                    if v != keep_version:
                        v.delete()
                for r in recs:
                    if r != rec_keep:
                        r.delete()
                q.get(**lookup)
            else:  # version for multiple edit concept
                vs = q.filter(**lookup).order_by("created")
                for v in vs[1:]:
                    v.delete()
                return vs[0]

        return None

    @classmethod
    def get_lock(cls, request: HttpRequest):
        return signing.dumps({
            # "session_key": request.session.session_key,
            "user": request.user.fullname,
            "user_id": request.user.pk,
            "time": time.time(),
            "device": "test"
        })

    @classmethod
    def check_concept_lock(
        cls, request: HttpRequest, concept: models.RecordVersion,
        key: str | bool | None, delete=False
    ):
        if concept.user != request.user:
            return False, {"user": concept.user.fullname, "edit": True}
        if concept.lock:
            try:
                lock = signing.loads(concept.lock, max_age=settings.NOTEBOOK_RECORD_LOCK_DURATION)
                if key is True and lock["user_id"] == request.user.pk:
                    concept.lock = None
                elif concept.lock != key:
                    return False, lock
            except (signing.SignatureExpired, signing.BadSignature):
                concept.lock = None
        # if not delete:
        #     concept.lock = cls.get_lock(request)
        concept.save()
        return True, None if delete else time.time()

    def _get_concept(
            self, project=None, collection=None, record=None, user=None, select_related=None,
            key=None, to_delete=False, concept_checked: datetime.datetime | None = None
    ):

        concept = self._get_concept_cls(
            project, collection, record, user or self.request.user, select_related,
            request=self.request
        )
        if key is None:
            if concept:
                assert concept.modified is not None, "modified not set for concept?"
                if concept_checked and concept.modified > concept_checked:
                    # user checked the concept pripor to its last save time
                    raise OldConceptError()
            else:
                if concept_checked:
                    if record:  # check is there newer record version than concept check
                        lrv = models.RecordVersion.objects.get(
                            latest=True, concept=False, record=record
                        )
                        if lrv.created > concept_checked:
                            raise RecSavedError()

        if not concept:
            return None, True
        status, ts = self.check_concept_lock(self.request, concept, key, to_delete)
        return concept if status else None, ts

    @transaction.atomic
    def delete(self, req: HttpRequest, **kwargs):
        data = json.loads(req.body or "{}")
        if kwargs.get("delete_record"):
            recid = kwargs.get("record")
            rec = models.Record.objects.get(pk=recid)
            if rec.user != req.user:
                return HttpResponseForbidden(
                    "Only record author can delete his own record"
                )
            if rec.project_id is None:
                rec.recordversion_set.all().delete()
                rec.delete()
            rec.deleted = None if rec.deleted else timezone.now()
            rec.save()
            return JsonResponse({"status": True})
        proj = col = None
        try:
            if kwargs.get("template", False) and "record" in kwargs:
                rec = models.Record.objects.get(pk=kwargs["record"])
                if rec.user != req.user or rec.project:
                    raise PermissionDenied()
                rec.recordversion_set.all().delete()
                rec.delete()
            else:
                rec = None
                if "record" in kwargs:
                    rv, lock = self._get_concept(
                        record=kwargs["record"], select_related=["record__collection"],
                        to_delete=True, key=data.get("lock")
                    )
                    if not rv:
                        raise models.RecordVersion.DoesNotExist()
                    col = rv.record.collection
                    proj = rv.record.project
                    # rv.delete()
                else:
                    proj, col = dbutils.get_project_collection(kwargs, allow_template=False)
                    rv, lock = self._get_concept(proj, col, to_delete=True, key=data.get("lock"))
                    rec = rv.record if rv else None
                if not rv and lock:
                    return JsonResponse({
                        "status": False,
                        "lock": lock,
                    })

                if proj:
                    dbutils.perm_check(req.user, proj)
                files = None
                if rv:
                    files = set(rv.files.all().values_list("pk", flat=True))
                    rv.delete()
                if rec:
                    rec.delete()
                if files:
                    dbutils.clean_files(files)
        except models.RecordVersion.DoesNotExist:
            logger.debug("RecordVersion.DoesNotExist in delete")
        ret: dict = {
            "status": True,
        }
        if col:
            ret["collection"] = CollectionSerializer(col, allowed=COLLECTION_FILEDS).data
        # elif proj:
        #     ret["project"] = project_summary(proj.pk)

        return JsonResponse(ret)

    def concept_check_failed_reponse(self, err):
        return JsonResponse({
            "status": False,
            "close": True,
            "message": (
                "A newer version of this concept already exists"
                if isinstance(err, OldConceptError)
                else "A new version of this record was alredy created"
            )
        })

    @transaction.atomic
    def post(self, req: HttpRequest, **kwargs):
        proj, col = dbutils.get_project_collection(kwargs)
        # proj = Project.objects.get(pk=project)
        if proj:
            dbutils.perm_check(req.user, proj)
        # col = None
        # if collection:
        #     col = models.Collection.objects.get(pk=collection)
        # c_rv = c_rec = None
        c_rv, lock = None, None
        concept_checked = req.POST.get("conceptChecked")
        concept_checked = datetime.datetime.fromisoformat(concept_checked) if concept_checked else None

        try:
            c_rv, lock = self._get_concept(
                proj, col, key=req.POST.get("lock"), concept_checked=concept_checked
            )
            if not c_rv and lock is not True:
                return JsonResponse({
                    "status": False,
                    "lock": lock,
                })
            # c_rec = c_rv.record
        except models.RecordVersion.DoesNotExist:
            logger.debug("RecordVersion.DoesNotExist in post concept")
        except (OldConceptError, RecSavedError) as e:
            return self.concept_check_failed_reponse(e)
        concept = bool(req.POST.get("concept"))
        unlock = bool(req.POST.get("unlock"))
        no_change = bool(req.POST.get("noChange"))
        if concept and no_change and unlock and c_rv:
            c_rv.lock = None
            c_rv.save()
            return JsonResponse({
                "status": True,
                "concept": RecordVersionSerializer(c_rv, include=RECORD_VERSION_FIELDS).data,
            })

        if concept and no_change:
            return JsonResponse({"status": True})

        form = RecordForm(req.POST, concept=concept, instance=c_rv if concept else None)

        if form.is_valid():

            files = set(req.POST.getlist("file"))
            try:
                obj = form.save(proj, col, files, req.user, c_rv)
                obj.lock = self.get_lock(req) if concept and not unlock else None
                lock = time.time()
                obj.save()
                if not obj.record.concept and col:
                    col.prepend_custom_sort(obj.record.pk)
                if not concept:
                    self._process_metadata(obj, req.POST.get("metadata"))
            except MissingFile:
                return JsonResponse({
                    "status": False,
                    "message": (
                        "It appears that there is some image in text that "
                        "is not in attachments, that should not happen!"
                    ),
                })
            self.set_files(obj, req.POST, form.extra_files)

            ret: dict = {
                "status": True,
                "lockTime": lock,
                "extra_files": RecordFileSerializer(
                    form.extra_files, many=True, include=["thumbnails"],
                ).data
            }
            if concept:
                ret["concept"] = RecordVersionSerializer(obj, include=RECORD_VERSION_FIELDS).data
            else:
                ret["object"] = RecordSerializer(
                    obj.record, include=RECORD_FIELDS
                ).data
                ret["edited"] = dbutils.project_last_rec(proj)

            if col:
                ret["collection"] = CollectionSerializer(col, allowed=COLLECTION_FILEDS).data
            elif proj:
                ret["project"] = project_summary(proj.pk)
            return JsonResponse(ret)
        else:
            ret: dict = {
                "status": False,
                "form": ScreenxSerializer(form).get_result(),
            }
            if c_rv:
                ret["concept"] = {"lock": c_rv.lock}
                ret["lockTime"] = lock
            return JsonResponse(ret)

    @transaction.atomic
    def put(self, req: HttpRequest, record: int):
        data, _ = parse_request_data(req)
        rec = models.Record.objects.get(pk=record)
        if rec.project:
            dbutils.perm_check(req.user, rec.project)
        else:
            if rec.user != req.user:
                raise PermissionDenied()
        concept = bool(data.get("concept"))
        unlock = bool(data.get("unlock"))
        concept_checked = data.get("conceptChecked")
        concept_checked = datetime.datetime.fromisoformat(concept_checked) if concept_checked else None

        c_rv = None
        no_change = bool(data.get("noChange"))
        try:
            c_rv, lock = self._get_concept(
                record=rec, key=data.get("lock"), concept_checked=concept_checked
            )

            if not c_rv and lock is not True:
                return JsonResponse({
                    "status": False,
                    "lock": lock,
                })
            if concept and no_change and unlock and c_rv:
                c_rv.lock = None
                c_rv.save()
                return JsonResponse({
                    "status": True,
                    "concept": RecordVersionSerializer(c_rv, include=RECORD_VERSION_FIELDS).data,
                })

            if concept and no_change:
                return JsonResponse({"status": True})
        except models.RecordVersion.DoesNotExist:
            logger.debug("RecordVersion.DoesNotExist in record post")
        except (OldConceptError, RecSavedError) as e:
            return self.concept_check_failed_reponse(e)
        form = RecordForm(data, concept=concept, instance=c_rv if concept else None)
        if form.is_valid():
            files = set(data.getlist("file"))
            try:
                obj = form.update(rec, files, req.user, c_rv)
                if not concept:
                    self._process_metadata(obj, data.getlist("metadata"))
                obj.lock = self.get_lock(req)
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

            ret: dict = {
                "status": True,
                "extra_files": RecordFileSerializer(
                    form.extra_files, many=True, include=["thumbnails"],
                ).data
            }
            if concept:
                obj.lock = None if unlock else self.get_lock(req)
                obj.save()
                ret["concept"] = RecordVersionSerializer(obj, include=RECORD_VERSION_FIELDS).data
                ret["lockTime"] = time.time()
            else:
                obj.lock = None
                obj.save()
                ret["object"] = RecordSerializer(rec, include=RECORD_FIELDS).data
                ret["edited"] = dbutils.project_last_rec(rec.project)
            if rec.collection:
                ret["collection"] = CollectionSerializer(
                    rec.collection, allowed=COLLECTION_FILEDS
                ).data
            elif rec.project_id:
                ret["project"] = project_summary(rec.project_id)

            return JsonResponse(ret)
        else:
            return JsonResponse({
                "status": False,
                "form": ScreenxSerializer(form).get_result()
            })

    @classmethod
    @transaction.atomic
    def upload_file(cls, req: HttpRequest):
        res = []
        if req.method not in {"POST", "PATCH"}:
            return HttpResponseNotAllowed(["POST", "PATCH"])

        if req.method == "PATCH":
            data = json.loads(req.body)
            file = data.get("file")
            name = data.get("name")
            try:
                obj = cls.get_file_obj(file)
                obj.name = name
                obj.save()
                return JsonResponse({
                    "status": True
                })
            except PermissionDenied:
                return HttpResponseForbidden("Not authorized to access this file.")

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
            if not getattr(f, "name", None):
                f.name = "image.png"
            if "json" in req.POST:
                f.json_data = req.POST["json"]
            files.append(f)
            # bio.content_type = "image/png"

        # if req.FILES and "files" in req.FILES:
        upload_params = {}
        for a in ["record", "concept"]:
            try:
                val = int(req.POST.get("record"))
                upload_params[a] = val
            except (ValueError, TypeError):
                pass

        errors = []
        if req.POST.get("convert"):
            task_files = []
            for f in files:
                td = tempfile.mkdtemp(prefix='sxnotebook-convert')
                fn = sanitize_filename(f.name)

                with open(join_path(td, fn), "wb") as w:
                    w.write(f.read())
                task_files.append((td, fn, f.name, f.content_type))
            ares = notebook_videos.delay(task_files, upload_params)
            return JsonResponse({
                "async": ares.id,
            })

            # files, errors = convert_videos(files)
        for f in files:
            rf = dbutils.save_file(f, f.name, **upload_params)
            res.append(
                RecordFileSerializer(
                    rf, include=["thumbnails"],
                ).data
            )

        return JsonResponse({
            "files": res,
            "errors": errors,
        })
        # return HttpResponseBadRequest()

    @classmethod
    def record_versions(cls, req, record):
        res = models.RecordVersion.objects.filter(
            record_id=record, latest=False, concept=False
        ).values_list(
            "pk", "created", "user__first_name", "user__last_name", "user__username",
            "signed_time", "signed_by__username", "signed_by__first_name",
            "signed_by__last_name", "record__imported",
        ).order_by("created")

        def user_name(fn, ln, un):
            return f"{fn} {ln}".strip() or un

        ret = [{
            "id": pk, "created": c.isoformat(), "user": user_name(ufn, uln, uun),
            "signed": sgt, "signed_by": user_name(sgu, sgf, sgl) if sgt else None,
            "imported": im if im and idx == 0 else None
        } for idx, (pk, c, ufn, uln, uun, sgt, sgu, sgf, sgl, im) in enumerate(res)]

        return JsonResponse({
            "results": ret,
        })

    @classmethod
    def get_version(cls, req, version):
        rv = models.RecordVersion.objects.get(pk=version)
        diff = req.GET.get("diff")
        prev_rv = None
        dmp = None
        # is diff, we gotta recreate the record
        if rv.text.startswith("@@") or (rv.text == "" and not rv.latest):
            try:
                rvs = list(models.RecordVersion.objects.filter(
                    record_id=rv.record_id, created__gt=rv.created, concept=False
                ).order_by("-created"))
                if not rvs[0].latest:
                    raise Exception("Whoops")
                text = rvs[0].text
                dmp = diff_match_patch()
                for r in [*rvs[1:], rv]:
                    text, _ = dmp.patch_apply(dmp.patch_fromText(r.text), text)
                rv.text = text
                if diff == "prev":
                    prev_rv = models.RecordVersion.objects.filter(
                        record_id=rv.record_id, created__lt=rv.created, concept=False
                    ).order_by("-created").first()
                    if prev_rv:
                        prev_text, _ = dmp.patch_apply(dmp.patch_fromText(prev_rv.text), text)
                        prev_rv.text = prev_text
                    else:
                        prev_rv = False

            except ValueError:
                logger.warning("ERROR in parsing diff", exc_info=True)

        elif diff == "prev":
            prev_rv = models.RecordVersion.objects.filter(
                record_id=rv.record_id, created__lt=rv.created, concept=False
            ).order_by("-created").first()
            if prev_rv:
                if prev_rv.text.startswith("@@") or prev_rv.text == "":
                    if not dmp:
                        dmp = diff_match_patch()
                    prev_text, _ = dmp.patch_apply(dmp.patch_fromText(prev_rv.text), rv.text)
                    prev_rv.text = prev_text

        if prev_rv:
            rv.text = html_diff(prev_rv.text, rv.text)

        if diff == "latest":
            fv = models.RecordVersion.objects.get(record=rv.record_id, latest=True)
            rv.text = html_diff(rv.text, fv.text)

        # NOTE: text should already be safe HTML,
        # but glitches in the diff libs could expose new weakpoints
        rv.text = SANITIZER.clean(rv.text)
        if prev_rv:
            prev_rv.text = SANITIZER.clean(prev_rv.text)

        return JsonResponse({
            "object": RecordVersionSerializer(rv, include=RECORD_VERSION_FIELDS).data
        })

    @classmethod
    def get_version_ord(cls, req: HttpRequest, version):
        version = models.RecordVersion.objects.get(pk=version)

        return JsonResponse({
            "ord": models.RecordVersion.objects.filter(
                record_id=version.record_id, created__lt=version.created, concept=False
            ).count() + 1
        })

    @classmethod
    def get_concept(cls, req: HttpRequest):
        data = req.GET
        record_id = data.get("record") or None
        # lookup = {"user": req.user, "request": req}
        fu = bool(data.get("force_unlock"))
        project, collection = None, None
        if not record_id:
            if not data.get("template"):
                project = data.get("project")
                collection = data.get("collection")

        ret = None
        concept = cls._get_concept_cls(project, collection, record_id, user=req.user, request=req)
        lock = None
        if concept:
            status, lock = cls.check_concept_lock(req, concept, data.get("lock") or fu or None)
            if not status and lock is not True:
                return JsonResponse({
                    "status": False,
                    "lock":  lock,
                })
            ret = RecordVersionSerializer(concept, include=RECORD_VERSION_FIELDS).data
            # ret = RecordVersionSerializer(
            #     models.RecordVersion.objects.get(
            #         concept=True, **lookup
            #     ), include=RECORD_VERSION_FIELDS
            # ).data
            ret["lockTime"] = lock
        ret_data = {
            "status": True,
            "result": ret,
            "time": timzone.now(),
        }
        # if recid and ret is None:
        if record_id:
            ret_data["record"] = RecordSerializer(
                models.Record.objects.get(pk=record_id),
                include=RECORD_FIELDS
            ).data

        return JsonResponse(ret_data)

    @classmethod
    def get_file_obj(cls, fid: int) -> models.RecordFile:
        if not dbutils.file_access_check(fid):
            raise PermissionDenied()
        return models.RecordFile.objects.get(id=fid)

    @classmethod
    def get_file(cls, req: HttpRequest, fid, name="", type=None):
        try:
            cls.get_file_obj(fid)
        except PermissionDenied:
            return HttpResponseForbidden('Not authorized to access this file.')
        except models.RecordFile.DoesNotExist:
            return HttpResponseNotFound()

        try:
            download = bool(int(req.GET.get("download", "0")))
        except (ValueError, TypeError):
            download = False

        # else:
        #     del resp["Content-Type"]
        fp, ft, fn = models.RecordFile.objects.values_list("file", "type", "name").get(id=fid)
        if type == "json":
            ft = "application/json"
            fp = f"{fp}_json"
        elif type:
            fp = f"{fp}_tn_{type}"
            ft = "image/jpeg"

        return maybe_safe_return_file(fp, ft, req, download, fn)

    # @staticmethod
    # def get_file(req, fid, name=None, type=None):
    #     if not dbutils.file_access_check_alt(fid):
    #         return HttpResponseForbidden('Not authorized to access this file.')
    #     try:
    #         obj = models.RecordFile.objects.get(id=fid)

    #         content_type = obj.type
    #         try:
    #             download = bool(int(req.GET.get("download", "0")))
    #         except Exception:
    #             download = False
    #         if type:
    #             if type == "object":
    #                 return obj
    #             elif type == "json":
    #                 content_type = "application/json"
    #                 f = open(f"{obj.file.path}_json", "r")
    #             else:
    #                 f = open(f"{obj.file.path}_tn_{type}", "rb")
    #                 # http://www.libpng.org/pub/png/spec/1.2/PNG-Structure.html
    #                 PNG_singnature = [137, 80, 78, 71, 13, 10, 26, 10]
    #                 fs = [b for b in f.read(8)]
    #                 content_type = (
    #                     "image/png" if fs == PNG_singnature else "image/jpeg"
    #                 )
    #                 f.seek(0)
    #             # if obj.type == "image/svg+xml":
    #         else:
    #             f = obj.file
    #         if obj.type.split("/")[0] == "video" and not download:
    #             return stream_video(obj.file.path, req, obj.type)
    #         resp = HttpResponse(f.read())
    #         resp["Content-Type"] = "application/octet-stream" if download else content_type
    #         resp["Content-Disposition"] = f'inline; filename="{obj.name}"'

    #         return resp
    #     except (FileNotFoundError, models.RecordFile.DoesNotExist):
    #         return HttpResponseNotFound()

    @classmethod
    @transaction.atomic
    def sign(cls, req):
        allowed_methods = ["GET", "POST"]
        if req.method not in allowed_methods:
            return HttpResponseNotAllowed(["POST", "GET"])
        user = req.user
        data = req.GET if req.method == "GET" else req.POST
        proj, coll = dbutils.get_project_collection(data, allow_template=False)
        try:
            current_coll = bool(int(data.get("currentCollection", "0")))
        except (ValueError, TypeError):
            current_coll = False
        cls.perm_check(user, proj, "supervisor")
        if req.method == "GET":
            cls.perm_check(user, proj)
            return JsonResponse({
                "count": dbutils.get_unsigned(proj, coll, current_coll).count(),
            })
        elif req.method == "POST":
            cls.perm_check(user, proj)
            try:
                recid = int(req.POST.get("record"))
                obj, count = dbutils.sign_records(proj, coll, req, recid, current_coll)
                return JsonResponse({
                    "status": True,
                    # "reload": res is True,
                    "signed": dbutils.project_signed(proj),
                    "count": count,
                    "object": RecordVersionSerializer(
                        obj, include=RECORD_VERSION_FIELDS
                    ).data if obj else None
                    # **(
                    #     {} if res is True else {
                    #     }
                    # )
                })
            except Exception:
                logger.warning("sign failed", exc_info=True)
                return HttpResponseBadRequest()
        return HttpResponseBadRequest()

    @classmethod
    def perm_check(cls, user: User, project: Project, ptype="contributor"):
        if not dbutils.project_permissions(user, project)[1 if ptype == "supervisor" else 0]:
            raise PermissionDenied()

    @classmethod
    def preview_xlsx(cls, req: HttpRequest, file: uuid.UUID, sheet=None):
        fobj = models.RecordFile.objects.get(pk=file)
        if (
            fobj.type == "text/csv"
            or os.path.splitext(fobj.name)[1].lower() == ".csv"
        ):
            res = preview_csv(fobj)
        else:
            res = preview_xlsx(fobj, sheet)
        return JsonResponse(res)

    @classmethod
    def preview_office(cls, req: HttpRequest, file: uuid.UUID, name=None):
        fobj = models.RecordFile.objects.get(pk=file)
        preview_name = f"{fobj.file.path}_preview"

        if os.path.exists(preview_name):
            with open(preview_name, "rb") as r:
                preview = r.read()
        else:
            preview = libre_convert(fobj.file)
            with open(preview_name, "wb") as w:
                w.write(preview)
        return HttpResponse(
            preview,
            content_type="application/pdf"
        )

    @staticmethod
    def search_autocomplete(req: HttpRequest):
        if "project" not in req.GET:
            return JsonResponse(dbutils.search_all(req.GET["q"], limit=10, autocomplete=True))

        proj, _ = dbutils.get_project_collection(req.GET, allow_template=False)
        contributor, _ = dbutils.project_permissions(req.user, proj)
        return JsonResponse({
            "result": dbutils.search_project(proj, req.GET["q"], contributor)
        })

    @staticmethod
    def search(req: HttpRequest):
        filter_project = [int(p) for p in req.GET.getlist("project") if p]
        filter_collection = [int(c) for c in req.GET.getlist("collection") if c]
        filter_tags = [t for t in req.GET.getlist("tag") if t]
        filter_users = [int(u) for u in req.GET.getlist("user") if u]
        return JsonResponse(dbutils.search_all(
            req.GET["q"],
            include_stats=True,
            limit=int(req.GET.get("limit", 50)),
            filter_collections=filter_collection,
            filter_projects=filter_project,
            filter_tags=filter_tags,
            filter_users=filter_users,
        ))

    # @classmethod
    # def import_file(cls, req):
    #     if req.method != "POST":
    #         return HttpResponseNotAllowed(["POST"])
    #     try:
    #         if "file" not in req.FILES:
    #             return JsonResponse({
    #                 "status": False,
    #                 "message": f"File not given",
    #             })
    #         f = req.FILES["file"]
    #         im = dbutils.ImportMHTML(f)
    #         content, files = im.import_all()
    #         # content, files = dbutils.importMHTML(f)

    #         return JsonResponse({
    #             "status": True,
    #             "values": {
    #                 "text": content,
    #                 "files": RecordFileSerializer(files, many=True, include=["thumbnails"]).data,
    #             }
    #         })
    #     except Exception as e:
    #         return JsonResponse({
    #             "status": False,
    #             "message": f"Error in parsing file {f.name}: {str(e)}",
    #         })

    @classmethod
    def get_record_ids(cls, req: HttpRequest, **kwargs):
        proj, col = dbutils.get_project_collection(kwargs)
        deleted = bool(int(req.GET.get("deleted", "0")))
        currentCollection = bool(int(req.GET.get("currentCollection", "0")))
        sort_by = req.GET.get("sortBy") or "default"

        qs = models.RecordVersion.objects.filter(record__project=proj,
                                                 record__concept=False,
                                                 latest=True)

        if not deleted:
            qs = qs.filter(record__deleted__isnull=True)
        if kwargs.get("template", False):
            qs = qs.filter(
                Q(public=True)
                | Q(user_groups__in=req.user.user_groups.all())
                | Q(record__user=req.user)
            )
        elif currentCollection:
            if col:
                qs = qs.filter(record__collection=col)
            else:
                qs = qs.filter(record__collection__isnull=True)

        else:
            if col:
                qs = qs.filter(record__collection__in=[
                    col.pk, *col.get_descendants().values_list("pk", flat=True)
                ])

        tag_filter = dbutils.record_tag_filter(proj, req.GET, deleted)
        person_filter = dbutils.record_person_filter(proj, req.GET, deleted)

        if tag_filter is not None and person_filter is not None:
            qs = qs.filter(record__pk__in= tag_filter & person_filter)
        elif tag_filter is not None:
            qs = qs.filter(record__pk__in=tag_filter)
        elif person_filter is not None:
            qs = qs.filter(record__pk__in=person_filter)

        ids = qs.order_by(
            "-created" if sort_by == "modified" else "-record__created", "-record__pk"
        ).values_list("record__pk", flat=True)
        if col:
            if sort_by == "default" and col.custom_sort is not None:
                idset = set(ids)
                cids = list(filter(lambda x: x in idset, col.custom_sort))
                cidset = set(cids)

                ids = [
                    *cids,
                    *filter(lambda x: x not in cidset, ids)
                ]

        return JsonResponse({
            "ids": list(ids),
        })

    @classmethod
    def get_record_collection_ids(cls, req: HttpRequest, **kwargs):
        """
        Get collection IDs with record counts for a list of record IDs.
        """
        data = req.GET if req.method == "GET" else req.POST
        proj, _ = dbutils.get_project_collection(kwargs)

        ids = [int(i) for i in data.getlist("ids[]")]

        collection_counts = models.Record.objects.filter(
            pk__in=ids,
            project=proj,
            collection__isnull=False
        ).values_list("collection_id").annotate(count=Count("id"))

        return JsonResponse({
            "collection_counts": dict(collection_counts),
        })

    @classmethod
    def get_records(cls, req: HttpRequest, **kwargs):
        data = req.GET if req.method == "GET" else req.POST
        proj, _ = dbutils.get_project_collection(kwargs)

        ids = [int(i) for i in data.getlist("ids[]")]
        try:
            if bool(int(data.get("headers", "0"))):
                res = []
                for recid, recc, rvc, label, meta in models.RecordVersion.objects.filter(
                    record__id__in=ids, latest=True
                ).values_list(
                    "record__id", "record__created", "created",
                    "label", "metadata"
                ):
                    res.append({
                        "id": recid,
                        "record_created": recc,
                        "created": rvc,
                        "label": label,
                        "metadata": meta,
                    })
                return JsonResponse({
                    "results": res,
                })

        except Exception:
            logger.warning("search_records failed", exc_info=True)

        id2idx = {rid: idx for idx, rid in enumerate(ids)}

        records = list(models.Record.objects.filter(project=proj, concept=False, pk__in=ids))
        records.sort(key=lambda r: id2idx[r.id])
        return JsonResponse({
            "results": RecordSerializer(
                records, include=RECORD_FIELDS, many=True
            ).data
        })

    @classmethod
    @transaction.atomic
    def move_records(cls, req: HttpRequest):
        if not req.method == "POST":
            return HttpResponseNotAllowed(["POST"])
        proj, collection = dbutils.get_project_collection(req.POST, allow_template=False)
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
    def tex(cls, req: HttpRequest, tex: str):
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
    def sanitize_html(cls, req: HttpRequest):
        if not req.method == "POST":
            return HttpResponseNotAllowed(["POST"])
        res = dbutils.sanitize_html(req, req.POST["html"], bool(req.POST.get("stripStyle")))
        return JsonResponse({
            "html": res["html"],
            "files": RecordFileSerializer(
                res["files"], many=True, include=["thumbnails"],
            ).data if res["files"] else [],
            "warnings": res["warnings"],
        })

def get_zenodo_upload(req: HttpRequest, record_id):
    uploads = models.ZenodoUpload.objects.filter(
        version__record_id=record_id,
        url__isnull=False
    ).order_by('-id')

    data = []

    for u in uploads:
        user = u.user
        if user.first_name and user.last_name:
            user_name = f"{user.first_name} {user.last_name}".strip()
        else:
            user_name = user.username

        data.append({
            "id": u.id,
            "url": u.url,
            "title": u.title,
            "user": user_name,
            "created": u.created.isoformat(),
            "draft": u.draft,
        })

    return JsonResponse(data, safe=False)

def get_zenodo_choices(req: HttpRequest, field_name: str):
    ZENODO_CHOICES = {
        "upload_type": ZENODO_UPLOAD_TYPES,
        "access_right": ZENODO_ACCESS_RIGHTS,
        "publication_type": ZENODO_PUBLICATION_TYPES,
        "image_type": ZENODO_IMAGE_TYPES,
    }

    if field_name not in ZENODO_CHOICES:
        return HttpResponseNotFound()

    choices = ZENODO_CHOICES[field_name]

    return JsonResponse({
        field_name: [
            {"value": value, "label": label}
            for value, label in choices
        ]
    })

def get_zenodo_extra_metadata(req):
    return JsonResponse({
        "fields": ZENODO_EXTRA_METADATA
    })

@transaction.atomic
def start_zenodo_upload(req, version_id):
    try:
        version = models.RecordVersion.objects.get(pk=version_id)
    except models.RecordVersion.DoesNotExist:
        raise Http404("Record version not found")

    upload = models.ZenodoUpload.objects.filter(version_id=version_id, url__isnull=True).first()

    if not upload:
        creators = _create_creators(version)
        upload = models.ZenodoUpload.objects.create(
            version=version,
            user=version.user,
            creators=creators,
            title=version.label,
            description=version.text,
        )

    return JsonResponse({
        "status": True,
        "upload": upload.as_json(follow_fk=False, attachments=False),
    })

def _create_creators(version: models.RecordVersion):
    def creator_name(user):
        if user.first_name and user.last_name:
            return f"{user.last_name}, {user.first_name}"
        return user.username

    def creator_organizations(user):
        organizations = user.organizations.all()
        return [org.name for org in organizations if org.name != "None"]

    def creator(user):
        organizations = creator_organizations(user)
        return {
            "name": creator_name(user),
            "organizations": organizations,
            "affiliation": organizations[0] if organizations else None,
            "orcid": user.orcid,
            "validated_orcid": True if user.orcid else False,
        }

    record = version.record
    project = record.project
    assert project is not None
    other_roles = project.projectrole_set.all()

    creators = [creator(version.user)]

    for role in other_roles:
        user = role.user
        if user != version.user:
            creators.append(creator(user))

    return creators

@transaction.atomic
def publish_to_zenodo(req: HttpRequest, upload_id: int):
    try:
        upload = models.ZenodoUpload.objects.get(pk=upload_id)
    except models.ZenodoUpload.DoesNotExist:
        raise Http404("Zenodo upload not found")

    try:
        data = json.loads(req.body.decode('utf-8'))
    except json.JSONDecodeError:
        return JsonResponse({"status": False, "message": "Invalid JSON"}, status=400)

    fields = ["title", "description", "upload_type", "access_right", "creators", "extra_metadata", "draft"]

    new_upload = models.ZenodoUpload(
        version = upload.version,
        user = upload.user,
    )
    _set_allowed_fields(upload, new_upload, data, fields)
    try:
        _validate_allowed_fields(new_upload)
    except ValidationError as e:
        return JsonResponse({"status": False, "message":e.messages[0] if hasattr(e, 'messages') else str(e),}, status=400)
    new_upload.save()

    try:
        sandbox = _get_sandbox(new_upload)
        url = publish_to_zenodo_task(new_upload.pk, sandbox)
    except Exception as e:
        logger.exception("publish_to_zenodo failed (upload_id=%s, new_upload=%s)", upload_id, new_upload.pk)
        return JsonResponse({"status": False, "message": str(e)}, status=500)

    return JsonResponse({
        "status": True,
        "url": url,
    })

def _set_allowed_fields(upload: models.ZenodoUpload, new_upload: models.ZenodoUpload, data, fields: list[str]):
    for field in fields:
        if field in data:
            setattr(new_upload, field, data[field])
        else:
            setattr(new_upload, field, getattr(upload, field))

def _validate_allowed_fields(upload: models.ZenodoUpload):
    if not upload.title:
        raise ValidationError("Title is required")
    if not upload.description:
        raise ValidationError("Description is required")
    if not upload.upload_type:
        raise ValidationError("Upload type is required")
    if not upload.access_right:
        raise ValidationError("Access right is required")
    if not upload.creators or not isinstance(upload.creators, list) or len(upload.creators) == 0:
        raise ValidationError("At least one creator is required")

    for creator in upload.creators:
        if not creator.get("name"):
            raise ValidationError("Each creator must have a name")
        if creator.get("orcid") and creator.get("validated_orcid") == False:
            validate_orcid(creator["orcid"])

    if upload.upload_type == "publication":
        if not upload.extra_metadata.get("publication_type"):
            raise ValidationError("Publication type is required for publication upload type")

    if upload.upload_type == "image":
        if not upload.extra_metadata.get("image_type"):
            raise ValidationError("Image type is required for image upload type")

    if upload.access_right == "embargoed":
        if not upload.extra_metadata.get("embargo_date"):
            raise ValidationError("Embargo date is required for embargoed access right")

    if upload.extra_metadata:
        if upload.extra_metadata.get("doi"):
            doi = upload.extra_metadata["doi"]
            if not re.match(r"^10.\d{4,9}/[-._;()/:A-Z0-9]+$", doi, re.IGNORECASE):
                raise ValidationError("Invalid DOI format")

def _get_sandbox(upload):
    return upload.extra_metadata.get("sandbox")
