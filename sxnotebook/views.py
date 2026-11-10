from screenx.base import BrowseTableFieldDict
import io
import json
import logging
import os
import base64
import shutil
import tempfile
import time
from typing import Iterable, NamedTuple, Any
import uuid
import datetime

from diff_match_patch import diff_match_patch  # pyrefly: ignore[implicit-reexport]
from collections import defaultdict, OrderedDict
from html_diff import diff as html_diff

from django.http import (
    Http404, HttpRequest, HttpResponseBadRequest, JsonResponse, HttpResponseNotAllowed, HttpResponse,
    HttpResponseForbidden, HttpResponseNotFound
)
from django.core.exceptions import PermissionDenied
from django.core import signing
from django.utils import timezone, datastructures
from django.db.models import Model, Q, Max, Count
from django.db import transaction
from django.urls import reverse
from django.conf import settings

from django_utils.middleware import get_current_request

from screenx.base import ScreenxView, Browse
from screenx.views_projects import ProjectBrowse
from screenx.models import Project, User
from screenx.api.serializers import ProjectSerializer
from screenx.utils import maybe_safe_return_file, parse_request_data
from screenx.file_utils import join_path, sanitize_filename
from screenx.forms import ScreenxSerializer
from screenx import export
from screenx.html_sanitization import SANITIZER

from sxmetadata.edit import MetadataEditBase

from screenx.utils_projects import TABLE_FIELDS as TF

from .api.serializers import (
    RecordSerializer, CollectionSerializer, RecordVersionSerializer, RecordFileSerializer,
    collection_summary, has_concept,
)
from . import models
from .utils import (
    preview_xlsx, preview_csv, COLLECTION_FILEDS, RECORD_VERSION_FIELDS, RECORD_FIELDS,
    tex2svg, libre_convert
)
from . import utils_db as dbutils
from .forms import RecordForm, MissingFile, NoChange
from .tasks import archive_notebooks, export_name, notebook_videos


logger = logging.getLogger(__name__)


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
    exports = OrderedDict()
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
        ret["module"] = "sxnotebook"
        return ret


def project_summary(project_id: int):
    return {
        "summary": collection_summary(project_id).get(None),
        "has_concept": has_concept(project_id).get(None, (False, False)),
    }


class OldConceptError(Exception):
    pass


class RecSavedError(Exception):
    pass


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
        if concept.lock:
            try:
                lock = signing.loads(concept.lock, max_age=settings.NOTEBOOK_RECORD_LOCK_DURATION)
                if key is True and lock["user_id"] == request.user.pk:
                    concept.lock = None
                elif concept.lock != key:
                    return False, lock
            except (signing.SignatureExpired, signing.BadSignature):
                concept.lock = None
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
                    # user checked the concept prior to its last save time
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
                if data.get("revision", False):
                    rec.recordversion_set.filter(concept=True).delete()
                else:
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

        return JsonResponse(ret)

    def concept_check_failed_reponse(self, err):
        return JsonResponse({
            "status": False,
            "close": True,
            "message": (
                "A newer version of this concept already exists"
                if isinstance(err, OldConceptError)
                else "A new version of this record was already created"
            )
        })

    def save_record(
        self, req, data, *, project=None, collection=None, record=None, concept=False,
        record_version=None, unlock=False, user=None
    ):
        form = RecordForm(data, concept=concept, instance=record_version if concept else None)
        new = record is None
        lock = time.time()
        if form.is_valid():

            files = set(data.getlist("file"))
            try:
                if new:
                    obj = form.save(project, collection, files, user or req.user, record_version)
                else:
                    obj = form.update(record, files, user or req.user, record_version)
                obj.lock = self.get_lock(req) if concept and not unlock else None
                obj.save()
                if new and not obj.record.concept and collection:
                    collection.prepend_custom_sort(obj.record.pk)
                if not concept:
                    self._process_metadata(obj, data.get("metadata"))
            except MissingFile:
                return {
                    "status": False,
                    "message": (
                        "It appears that there is some image in text that "
                        "is not in attachments, that should not happen!"
                    )
                }
            except NoChange:
                return {
                    "status": False,
                    "message": "No change detected",
                    "type": "info",
                    "no_change": True,
                }
            self.set_files(obj, data, form.extra_files)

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
                ret["edited"] = dbutils.project_last_rec(project)

            if collection:
                ret["collection"] = CollectionSerializer(collection, allowed=COLLECTION_FILEDS).data
            elif project:
                ret["project"] = project_summary(project.pk)
            return ret
        else:
            ret: dict = {
                "status": False,
                "form": ScreenxSerializer(form).get_result(),
            }
            if record_version:
                ret["concept"] = {"lock": record_version.lock}
                ret["lockTime"] = lock
            return ret

    class RecQueryParams(NamedTuple):
        concept_checked: datetime.datetime
        concept: bool
        unlock: bool
        no_change: bool
        lock: str

    def _get_prams(self, data) -> RecQueryParams:
        """Common params grab from request for POST and PUT methods"""
        concept_checked = data.get("conceptChecked")
        concept_checked = datetime.datetime.fromisoformat(concept_checked) if concept_checked else None
        concept = bool(data.get("concept"))
        unlock = bool(data.get("unlock"))
        no_change = bool(data.get("noChange"))
        lock = data.get("lock")
        return self.RecQueryParams(
            concept_checked,
            concept,
            unlock,
            no_change,
            lock,
        )

    @transaction.atomic
    def post(self, req: HttpRequest, **kwargs):
        proj, col = dbutils.get_project_collection(kwargs)
        if proj:
            dbutils.perm_check(req.user, proj)
        c_rv, lock = None, None
        params = self._get_prams(req.POST)

        try:
            c_rv, lock = self._get_concept(
                proj, col, key=params.lock, concept_checked=params.concept_checked
            )
            if not c_rv and lock is not True:
                return JsonResponse({
                    "status": False,
                    "lock": lock,
                })
        except models.RecordVersion.DoesNotExist:
            logger.debug("RecordVersion.DoesNotExist in post concept")
        except (OldConceptError, RecSavedError) as e:
            return self.concept_check_failed_reponse(e)
        if params.concept and params.no_change and params.unlock and c_rv:
            c_rv.lock = None
            c_rv.save()
            return JsonResponse({
                "status": True,
                "concept": RecordVersionSerializer(c_rv, include=RECORD_VERSION_FIELDS).data,
            })

        if params.concept and params.no_change:
            return JsonResponse({"status": True})

        return JsonResponse(
            self.save_record(
                req, req.POST, project=proj, collection=col, concept=params.concept,
                record_version=c_rv, unlock=params.unlock
            )
        )

    @transaction.atomic
    def put(self, req: HttpRequest, record: int):
        data, _ = parse_request_data(req)
        rec = models.Record.objects.get(pk=record)
        if rec.project:
            dbutils.perm_check(req.user, rec.project)
        else:
            if rec.user != req.user:
                raise PermissionDenied()
        params = self._get_prams(data)

        c_rv = None
        try:
            c_rv, lock = self._get_concept(
                record=rec, key=data.get("lock"), concept_checked=params.concept_checked
            )

            if not c_rv and lock is not True:
                return JsonResponse({
                    "status": False,
                    "lock": lock,
                })
            if params.concept and params.no_change and params.unlock and c_rv:
                c_rv.lock = None
                c_rv.save()
                return JsonResponse({
                    "status": True,
                    "concept": RecordVersionSerializer(c_rv, include=RECORD_VERSION_FIELDS).data,
                })

            if params.concept and params.no_change:
                return JsonResponse({"status": True})
        except models.RecordVersion.DoesNotExist:
            logger.debug("RecordVersion.DoesNotExist in record post")
        except (OldConceptError, RecSavedError) as e:
            return self.concept_check_failed_reponse(e)

        return JsonResponse(
            self.save_record(
                req, data, record=rec, concept=params.concept,
                record_version=c_rv, unlock=params.unlock
            )
        )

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

    def get_concept(self):
        req = self.request
        data = req.GET
        record_id = data.get("record") or None
        fu = bool(data.get("force_unlock"))
        take_over = bool(data.get("take_over"))
        project, collection = None, None
        if not record_id:
            if not data.get("template"):
                project = data.get("project")
                collection = data.get("collection")

        ret = None
        concept = self._get_concept_cls(project, collection, record_id, user=req.user, request=req)
        lock = None
        if concept:
            status, lock = self.check_concept_lock(req, concept, data.get("lock") or fu or None)
            if not status and lock is not True:
                return JsonResponse({
                    "status": False,
                    "lock":  lock,
                })
            ret = RecordVersionSerializer(concept, include=RECORD_VERSION_FIELDS).data
            ret["lockTime"] = lock
        ret_data: dict[str, Any] = {
            "status": True,
            "result": ret,
        }

        record = None
        if record_id:
            record = models.Record.objects.get(pk=record_id)
        if concept and take_over:
            data = datastructures.MultiValueDict()
            data["label"] = concept.label
            data["text"] = concept.text
            data["metadata"] = json.dumps(concept.metadata or {})
            data["tags"] = ",".join(concept.tags.all().values_list("name", flat=True))
            data.setlist("file", [*concept.files.all().values_list("id", flat=True)])
            res = self.save_record(req, data, record=record, record_version=concept, user=concept.user)
            no_change = res.get("no_change")
            if res["status"] or no_change:
                ret_data["result"] = None
                record = models.Record.objects.get(pk=record_id)
                if no_change:
                    concept.delete()
            else:
                ret_data["status"] = False
            if ret_data["status"] is False:
                message = ["Record could not be saved"]
                if res["message"]:
                    message.extend((": ", res["message"]))
                elif res["form"]:
                    message.append("due to error(s) in form: ")
                    errs = []
                    for k, v in res["form"]["errors"].items():
                        errs.append(f"{k}: {v}")
                    message.append(", ".join(errs))
                return JsonResponse({
                    "status": False,
                    "message": "".join(message)
                })

        if record:
            ret_data["record"] = RecordSerializer(
                record,
                include=RECORD_FIELDS
            ).data
        ret_data["time"] = timezone.now()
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

        fp, ft, fn = models.RecordFile.objects.values_list("file", "type", "name").get(id=fid)
        if type == "json":
            ft = "application/json"
            fp = f"{fp}_json"
        elif type:
            fp = f"{fp}_tn_{type}"
            ft = "image/jpeg"

        return maybe_safe_return_file(fp, ft, req, download, fn)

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
                    "signed": dbutils.project_signed(proj),
                    "count": count,
                    "object": RecordVersionSerializer(
                        obj, include=RECORD_VERSION_FIELDS
                    ).data if obj else None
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
            qs = qs.filter(record__pk__in=tag_filter & person_filter)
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
        if req.method != "POST":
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
        if req.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        res = dbutils.sanitize_html(req, req.POST["html"], bool(req.POST.get("stripStyle")))
        return JsonResponse({
            "html": res["html"],
            "files": RecordFileSerializer(
                res["files"], many=True, include=["thumbnails"],
            ).data if res["files"] else [],
            "warnings": res["warnings"],
        })
