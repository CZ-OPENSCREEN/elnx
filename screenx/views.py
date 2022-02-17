import json
import datetime
import re
import types
import os
import shutil
import tempfile
import math
import abc
import zipfile
import tarfile
# import gzip
from collections import OrderedDict
from contextlib import ExitStack

from bitarray import bitarray
from bitarray.util import ba2hex

from django.http import (
    JsonResponse, HttpResponse, StreamingHttpResponse, HttpResponseBadRequest, Http404
)
from django.views import View
from django.views.generic import TemplateView, UpdateView
from django.urls import reverse, reverse_lazy  # , path
from django.db import models
from django.contrib.auth import authenticate, logout, login
from django.contrib.auth import get_user_model
from django.contrib.messages import success as msgs
from django.contrib.contenttypes import models as ctt_models
from django.template.response import TemplateResponse
from django.conf import settings

from django_utils.urls import path as ppath

from . import forms, models as screenx_models
from .utils import ImportFiles
from .export import ExportXLS, ExportCSV, ExportJSON  # , ExportFormat

User = get_user_model()


class Login(View):

    def post(self, req):
        username = req.POST["username"]
        password = req.POST["password"]
        user = authenticate(req, username=username, password=password)
        if user:
            login(req, user)
        return JsonResponse({
            "result": user is not None,
        })

    def get(self, req):
        logout(req)
        return JsonResponse({
            "result": True,
        })


STRINGS = (models.CharField, models.TextField)
NUMBERS = (models.IntegerField, models.FloatField)
DATES = (models.DateTimeField, models.DateField)


class Browse(TemplateView, abc.ABC):

    template_name = "base.html"
    bundle = "browse"

    @abc.abstractmethod
    def model(self):
        pass

    @abc.abstractmethod
    def serializer(self):
        pass

    app_namespace = None
    row_component = "Default"
    detail_component = "DetailComponent"
    pre_pagination_component = None
    post_pagination_component = None
    browse_include = []
    browse_exclude = []
    detail_include = []
    detail_exclude = []
    export_include = []
    export_exclude = []
    export_batch_size = 1000
    filters = {}

    # specify fields for fulltext search. If empty, all CharFields will be taken.
    fulltext_fields = []

    exports = OrderedDict([
        ("csv", ExportCSV),
        ("excel", ExportXLS),
        ("json", ExportJSON),
    ])

    @classmethod
    def browse_cfg(cls):
        return {
            "model": cls.model._meta.model_name,
            "idlist": reverse(f"{cls.app_namespace}:idlist"),
            "getObjects": reverse(f"api:{cls.model.__name__}-list"),
            "detail": reverse(f"{cls.app_namespace}:detail", args=("0000", )),
            "getFilters": reverse(f"{cls.app_namespace}:get-filters"),
            "filter": reverse(f"{cls.app_namespace}:filter", args=("0000",)),
            "sort": reverse(f"{cls.app_namespace}:sort", args=("0000",)),
            "export": reverse(f"{cls.app_namespace}:export"),
            "rowComponent": cls.row_component,
            "detailComponent": cls.detail_component,
            "prePaginationComponent": cls.pre_pagination_component,
            "postPaginationComponent": cls.post_pagination_component,
            "include": cls.browse_include,
            "exclude": cls.browse_exclude,
            "detailInclude": cls.detail_include,
            "fields": cls.model.fields(),
            "objecttype": ctt_models.ContentType.objects.get_for_model(cls.model).id,
            "exports": [
                {
                    "name": e.name,
                    "label": e.label,
                    "streaming": e.streaming,
                } for e in cls.exports.values()
            ] if cls.serializer else None
        }

    @classmethod
    def default_context(cls):
        context = {
            "bundle": cls.bundle,
            "js_data": {
                "browseCfg": json.dumps(cls.browse_cfg())
            },
            "urls": {
                "idlist": reverse(f"{cls.app_namespace}:idlist"),
                # "getObjects": reverse(f"{cls.app_namespace}:get-objects"),
                # "saveObjects": reverse(f"{cls.app_namespace}:save-objects"),
                "detail": reverse(f"{cls.app_namespace}:detail", args=("0000",)),
                "getFilters": reverse(f"{cls.app_namespace}:get-filters"),
                "filter": reverse(f"{cls.app_namespace}:filter", args=("0000",)),
                "sort": reverse(f"{cls.app_namespace}:sort", args=("0000",)),
            }
        }
        return context

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.default_context())
        return context

    @classmethod
    def get_ids(cls):
        return cls.model.objects.all().values_list("pk", flat=True).order_by("pk")

    @classmethod
    def idlist(cls, req):
        ids = list(cls.get_ids())
        arr = []
        last_id = 0
        for i in ids:
            diff = i - last_id - 1
            if diff:
                arr.extend([False] * diff)
            arr.append(True)
            last_id = i
        arr.extend([False for x in range(4 - (len(arr) % 4))])
        arr.reverse()
        ba = bitarray(arr)
        fp = f"0x{ba2hex(ba)}"

        return JsonResponse({
            # "ids": ids,
            "fp": fp,
        })

    @classmethod
    def export_iterator(cls, ids, export_obj):
        bs = cls.export_batch_size
        batches = math.ceil(len(ids) / bs)

        buffer = []
        # cfg_obj = cfg()
        for bi in range(batches):
            id_slice = ids[bi * bs:bi * bs + bs]
            objs = []
            query = cls.get_object(id_slice)
            objects = query.count()
            for oi, d in enumerate(
                cls.serializer(
                    query,
                    many=True,
                    include=(
                        cls.export_include if export_obj.include is None
                        else export_obj.include
                    ),
                    exclude=(
                        cls.export_exclude if export_obj.exclude is None
                        else export_obj.exclude
                    ),
                ).data
            ):
                if export_obj.serialize_many:
                    objs.append(d)
                else:
                    buffer.append(
                        export_obj.format(
                            d, batch_idx=bi, batches=batches, object_idx=oi, objects=objects
                        )
                    )
            if objs:
                buffer.append(export_obj.format(objs, batch_idx=bi, batches=batches))
            yield export_obj.join.join(buffer)
            buffer = []

    @classmethod
    def export(cls, req):
        frm = req.POST.get("format", "csv")
        ids = req.POST["ids"].split(",")
        export_cls = cls.exports.get(frm)
        if export_cls is None:
            return HttpResponseBadRequest(f"Export format {frm} not recognized.")

        export_obj = export_cls(cls.exports)
        if export_obj.streaming:
            resp = StreamingHttpResponse(cls.export_iterator(ids, export_obj))
            resp["X-Accel-Buffering"] = "no"
        else:
            resp = HttpResponse(
                export_obj.format(
                    cls.serializer(
                        cls.get_object(ids),
                        many=True,
                        include=(
                            cls.export_include if export_obj.include is None
                            else export_obj.include
                        ),
                        exclude=(
                            cls.export_exclude if export_obj.exclude is None
                            else export_obj.exclude
                        ),
                    ).data,
                    batch_idx=None,
                    batches=None,
                )
            )
        resp["Content-Disposition"] = f"attachment; filename=export{export_cls.extension}"
        return resp

    @classmethod
    def urls(cls):
        return [
            ppath("", cls.as_view(), name="browse"),
            # ppath("objects", cls.get_objects, name="get-objects"),
            ppath("idlist", cls.idlist, name="idlist"),
            ppath("filter/<str:name>", cls.filter, name="filter"),
            ppath("filters", cls.get_filters, name="get-filters"),
            ppath("sort/<str:name>", cls.sort_records, name="sort"),
            ppath("<int:pk>", cls.detail, name="detail"),
            ppath("export", cls.export, name="export"),
        ]

    @classmethod
    def add_fields_to_not_created_object(cls, data):
        return data

    @classmethod
    def get_object(cls, pk):
        if isinstance(pk, list):
            return cls.model.objects.filter(pk__in=pk)
        else:
            query = cls.model.objects.filter(pk=pk)
            if not query.count():
                raise Http404
        return query

    @classmethod
    def detail(cls, req, create=False, **kwargs):
        if not create:
            query = cls.get_object(kwargs["pk"])
            # query = cls.model.objects.filter(pk=kwargs["pk"])
            # if not query.count():
            #     raise Http404

        context = cls.default_context()
        context.update({"bundle": "detail"})
        # if cls.serializer:
        if create:
            data = cls.serializer(include=cls.detail_include).data
            data = cls.add_fields_to_not_created_object(data)
        else:
            data = cls.serializer(
                query.first(),
                include=cls.detail_include,
                exclude=cls.detail_exclude,
            ).data

        labels = {}
        for field in cls.model._meta.fields:
            labels[field.name] = field.verbose_name or field.name

        context["js_data"].update({
            "object": json.dumps(data),
            "labels": json.dumps(labels),
        })
        # else:
        #     if create:
        #         context["js_data"].update({
        #             "object": json.dumps(cls.model().as_json())
        #         })
        #     else:
        #         object = cls.list_objects(query, [e for e in cls.enrich])[0]
        #         context["js_data"].update({
        #             "object": json.dumps(object)
        #         })
        return TemplateResponse(req, cls.template_name, context)

    @classmethod
    def save_objects(cls, req):
        if req.method != 'POST':
            raise Exception()
        json_objects = json.loads(req.POST["json_objects"])
        # json_objects = json_req.get("json_objects", [])
        saved_ids = []
        if json_objects:  # and request.user.has_perm('app.add_model/edit')
            for json_object in json_objects:
                ob = cls.model.from_json(json_object)
                ob.save()
                saved_ids.append(ob.pk)
        query = cls.model.objects.filter(pk__in=saved_ids)
        res = cls.list_objects(query, [e for e in cls.enrich])
        return JsonResponse({
            "saved": True,
            "json_objects": res
        })

    @classmethod
    def get_all_filters(cls):
        filters = cls.default_filters()
        filters.update(cls.filters)
        return {k: v for k, v in filters.items() if v is not None}

    @staticmethod
    def serialize_filter(f):
        return {
            k: v for k, v in f.items()
            if not isinstance(
                v,
                (
                    types.FunctionType,
                    classmethod,
                )
            )
        }

    @classmethod
    def get_filters(cls, req):
        # TODO : unify!
        qdict = req.GET if req.method == "GET" else req.POST
        action = qdict.get("action", "list")
        if action == "list":
            flist = [f for f in cls.get_all_filters().values() if f.get("public", True)]
            flist.sort(key=lambda f: f["label"])
            return JsonResponse({
                "filters": [
                    cls.serialize_filter(f) for f in flist
                ]
            })
        elif action == "filter":
            filters = json.loads(qdict.get("filters", "[]"))
            ids = cls.get_ids()
            res = []
            for jsf in filters:
                try:
                    f, bfp, data = cls._filter(ids, jsf["name"], jsf.get("value", {}))
                    f = cls.serialize_filter(f)
                    f["bfp"] = bfp
                    if data:
                        f["data"] = data
                    f["value"] = jsf.get("value", {})
                    res.append(f)
                except Exception:
                    res.append({})
            return JsonResponse({
                "filters": res
            })

    @classmethod
    def get_filter(cls, name):
        if name == "filter":
            return {
                "name": "filter",
                "label": "Fulltext filter",
                "type": "str",
                "sortable": False,
                "filter": lambda *args, **kwargs: cls.fulltext_filter(*args, **kwargs),
            }

        if name == "pk":
            name = cls.model._meta.pk.name

        if name in cls.filters:
            return cls.filters[name]
        field = cls.model._meta.get_field(name)

        def base_sort():
            return []
        sort = base_sort
        ftype, fc, extra = None, None, {}
        if field.unique:
            ftype = "id"
            fc = cls.filter_id
        elif isinstance(field, STRINGS):
            ftype = "str"
            fc = cls.filter_attr_string
            if isinstance(field, models.CharField):
                sort = cls.fc_attr_factory(cls.sort_attr, field.name)
        elif isinstance(field, NUMBERS):
            ftype = "num"
            fc = cls.filter_attr_num
            sort = cls.fc_attr_factory(cls.sort_attr, field.name)
        elif isinstance(field, models.ForeignKey):
            ftype = "select"
            model = field.related_model
            extra["model"] = f"{model._meta.app_label}.{model._meta.model_name}"
            fc = cls.filter_fk
        elif isinstance(field, DATES):
            ftype = "date"
            fc = cls.filter_attr_date
            sort = cls.fc_attr_factory(cls.sort_attr, field.name)
        else:
            return False

        fr = {
            "name": field.name,
            "label": field.verbose_name,
            "type": ftype,
            "sort": sort,
            "sortable": sort is not base_sort,
            "filter": cls.fc_attr_factory(fc, field.name),
        }
        if field.choices:
            fr["choices"] = field.choices

        if field.null:
            fr["null"] = True
        fr.update(extra)
        return fr

    @classmethod
    def default_filters(cls):
        res = {}
        for field in cls.model._meta.fields:
            f = cls.get_filter(field.name)
            if f:
                res[field.name] = f
        return res

    @staticmethod
    def fc_attr_factory(fc, attr):
        def ret(**kwargs):
            return fc(attr, **kwargs)
        return ret

    @classmethod
    def sort_attr(cls, attr):
        return list(cls.model.objects.all().order_by(attr).values_list("pk", flat=True))

    @classmethod
    def fulltext_filter(cls, value, mode="contains", **kwargs):
        q = models.Q()
        fields = cls.fulltext_fields or []
        if not fields:
            for f in cls.model._meta.fields:
                if isinstance(f, models.CharField):
                    fields.append(f.name)

        if mode == "contains":
            values = re.split(r"\s+", value)
        else:
            values = [value]

        for val in values:
            if val:
                sq = models.Q()
                for f in fields:
                    sq |= models.Q(**{f"{f}__i{mode}": val})
                q &= sq
        return cls.model.objects.filter(q).values_list("pk", flat=True)

    @classmethod
    def filter_attr_string(cls, attr, value, mode="contains", **kwargs):
        value = value.strip()
        q = models.Q()
        if isinstance(value, list):
            q = q & models.Q(**{f"{attr}__in": value})
        else:
            if mode == "contains":
                values = re.split(r"\s+", value)
            else:
                values = [value]
            for val in values:
                q &= models.Q(**{
                    f"{attr}__i{mode}": val
                })
        return cls.model.objects.filter(q).values_list("pk", flat=True)

    @staticmethod
    def num_filter(attr, value, value2=None, mode="exact"):
        if mode == "range":
            f = {
                f"{attr}__gte": value,
                f"{attr}__lte": value2,
            }
        else:
            if isinstance(value, list):
                f = {f"{attr}__in": value}
            else:
                f = {
                    f"{attr}__{mode}": value
                }
        return f

    @classmethod
    def filter_attr_num(cls, attr, value, value2=None, mode="exact", **kwargs):
        nf = cls.num_filter(attr, value, value2, mode)
        return cls.model.objects.filter(**nf).values_list("pk", flat=True)

    @classmethod
    def filter_fk(cls, attr, value, **kwargs):
        if value is None:
            fil = {
                f"{attr}__isnull": True,
            }
        else:
            fil = {
                f"{attr}{'__in' if isinstance(value, list) else ''}": value
            }
        return cls.model.objects.filter(**fil).values_list("pk", flat=True)

    @classmethod
    def filter_id(cls, attr, values, **kwargs):
        v2idx = {}
        if isinstance(values, str):
            values = [v for v in re.split(",| |\n", values) if v]
        for idx, val in enumerate(values):
            v2idx[str(val)] = idx
        res = list(cls.model.objects.filter(**{f"{attr}__in": values}).values_list("pk", attr))

        ids = [x[0] for x in res]
        res.sort(key=lambda x: v2idx[str(x[1])])
        ids_order = [x[0] for x in res]

        return ids, {"ids": ids_order}

    @classmethod
    def filter_attr_date(cls, attr, date=None, date2=None, mode="exact", **kwargs):
        if mode == "null":
            return cls.model.objects.filter(
                **{f"{attr}__isnull": True}
            ).values_list("pk", flat=True)
        fmt = "%Y/%m/%d"
        date = datetime.datetime.strptime(date, fmt)
        date2 = datetime.datetime.strptime(date2, fmt) if date2 else None
        if mode == "exact":
            mode = "range"
            date2 = date
        if mode == "range":
            date = datetime.datetime.combine(date, datetime.time.min)
            date2 = datetime.datetime.combine(date2, datetime.time.max)

        return cls.filter_attr_num(attr, date, date2, mode, **kwargs)

    @classmethod
    def _filter(cls, ids, name, params):
        f = cls.get_filter(name)
        data = bfp = None
        try:
            res = f["filter"](**params)
            if isinstance(res, tuple):
                res, data = res
            res = set(res)
            arr = [id in res for id in ids]
            arr.extend([False for x in range(4 - (len(arr) % 4))])
            arr.reverse()
            ba = bitarray(arr)
            bfp = f"0x{ba2hex(ba)}"
        except Exception as e:
            print(e)
            pass
        return f, bfp, data

    @classmethod
    def filter(cls, req, name):
        params = json.loads(req.GET.get("params", "{}"))
        ids = cls.get_ids()
        f, bfp, data = cls._filter(ids, name, params)
        res = {
            "bfp": bfp
        }
        if data:
            res["data"] = data

        return JsonResponse(res)

    @classmethod
    def sort_records(cls, req, name):
        res = cls.get_filter(name)["sort"]()
        return JsonResponse({
            "sorted": res,
        })


class ProfileUpdate(UpdateView):

    template_name = "base.html"
    model = User
    form_class = forms.UserForm
    success_url = reverse_lazy("profile")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        form = ctx["form"]
        ctx["js_data"] = {
            "form": forms.ScreenxSerializer(form, True).serialize()
        }
        ctx["bundle"] = "profile"
        return ctx

    def get_object(self):
        return self.request.user

    def get_form(self):
        form = super().get_form()
        form.fields["username"].disabled = True
        form.fields["username"].help_text = ""
        form.fields["username"].required = False
        form.fields["email"].disabled = True
        return form

    def form_valid(self, form):
        ret = super().form_valid(form)
        msgs(self.request, "Profile was updated")
        return ret


class BigRequest(View):

    def get(self, req):
        dpath = tempfile.mkdtemp("bigrequest")
        d = os.path.split(dpath)[1]
        return JsonResponse({
            "dir": d
        })

    def post(self, req):
        name = req.POST["name"]
        data = req.POST["data"]
        d = req.POST["dir"]
        with open(os.path.join(tempfile.gettempdir(), d, f"{name}.json"), "w") as w:
            w.write(data)
        return JsonResponse({
            "msg": "ok",
        })


def attachment(req, aid):
    obj = screenx_models.Attachment.objects.get(pk=aid)
    resp = HttpResponse(obj.file.read())
    fn = os.path.split(obj.file.name)[-1]
    resp["Content-Disposition"] = f'attachment; filename={fn}'
    return resp


class HomeView(TemplateView):
    template_name = "base.html"

    def get_context_data(self, **kwargs):
        res = super().get_context_data(**kwargs)
        res["bundle"] = "home"

        return res


class Import(TemplateView):
    template_name = "base.html"

    def get_context_data(self, **kwargs):
        res = super().get_context_data(**kwargs)
        res["bundle"] = "import"
        i = ImportFiles(self.request.user)
        res["js_data"] = {
            "upload_files": json.dumps(i.get_all() or {}),
            "imports": [si.config() for si in settings.SCREENX_IMPORT]
        }
        return res

    def import_files(self, user, obj, params):
        i = ImportFiles(user)
        imported = []
        imported_res = []
        messages = []
        errors = []
        i.update_meta(obj.name, data={"importing": True})

        if obj.import_from_fileimport:
            status, res = obj.run_with_fileimport(i, **params)
            if status:
                messages = res.get("messages") or []
                i.complete(obj.name, res["files"])
                imported_res.extend(res["files"])
            else:
                errors = res.get("errors") or []
        elif obj.separate_files:
            for fn, fp in i.get_files(obj.name):
                with open(fp, "rb") as o:
                    status, msg = obj.run(o, **params)
                    if status:
                        imported.append((fn, {"messages": msg}))
                        imported_res.append({
                            "filename": fn,
                            "messages": msg,
                        })
                    else:
                        i.update_meta(obj.name, fn, {"import": {"errors": msgs}})
        else:
            with ExitStack() as stack:
                files = [
                    (fn, stack.enter_context(open(fp, "rb")))
                    for fn, fp in i.get_files(obj.name)
                ]
                status, res = obj.run(files, **params)

                if status:
                    messages = res.get("messages") or []
                    for f in res["files"]:
                        fn = f["filename"]
                        msg = f.get("messages") or []
                        imported.append((fn, {"messages": msg}))
                        imported_res.append({
                            "filename": fn,
                            "messages": msg,
                        })

                else:
                    errors = res.get("errors") or []
                    for f in res["files"]:
                        if not f["status"]:
                            i.update_meta(
                                obj.name,
                                f["filename"],
                                {"import": {"errors": f.get("errors") or []}}
                            )

        i.update_meta(obj.name, data={"importing": False})
        if imported:
            i.complete(obj.name, imported)

        return JsonResponse({
            "imported": imported_res,
            "errors": errors,
            "messages": messages,
            "files": i.get_all(),
        })
        # else:
        #     transaction.savepoint_rollback(savepoint)
        #     return JsonResponse({
        #         "errors": msgs,
        #         "files": i.get_all(),
        #     })

    def upload_file(self, user, obj, of):
        try:
            if of.name.endswith("zip") and obj.extract_archive:
                directory = None
                try:
                    directory = self.extract_archive(
                        of, filename=of.name, ignore_subfolders=obj.ignore_subfolders
                    )
                    i = ImportFiles(user)
                    with ExitStack() as stack:
                        files = [
                            (fn, stack.enter_context(open(os.path.join(directory, fn), "rb")))
                            for fn in os.listdir(directory)
                        ]
                        status, f_msg = obj.file_check(files, i)
                    msg = {
                        "extracted": True,
                        **f_msg
                    }
                    if status:
                        i.upload_dir(directory, obj.name, msg, of.name)
                        return JsonResponse(msg or {})
                finally:
                    if os.path.exists(directory):
                        shutil.rmtree(directory)
            elif not obj.separate_files:
                status, msg = obj.file_check([(of.name, of)])
            else:
                status, msg = obj.file_check(of)
        except Exception as e:
            status = False
            msg = [str(e)]
        if status:
            i = ImportFiles(user)
            of.seek(0)
            i.upload(of, obj.name, msg)
            return JsonResponse(msg or {})
        else:
            # resp = HttpResponseBadRequest(json.dumps(msg), content_type="application/json")
            resp = JsonResponse({
                "errors": msg,
            })
            resp.status_code = 400
            resp.reason_phrase = "File parsing failed"
            return resp

    def post(self, req):
        itype = req.POST.get("importType")
        i = ImportFiles(req.user)
        if i.get_meta(itype).get("importing", False):
            JsonResponse({
                "errors": ["Import is in progress"],
            })
        importCls = None
        for si in settings.SCREENX_IMPORT:
            if si.name == itype:
                importCls = si
                break
        if not importCls:
            return HttpResponseBadRequest(f"Invalid import type '{itype}'")
        import_obj = importCls()

        if req.POST.get("import"):
            params = json.loads(req.POST.get("params", "{}"))
            return self.import_files(req.user, import_obj, params)
        else:
            return self.upload_file(req.user, import_obj, req.FILES["file"])

    def delete(self, req):
        data = json.loads(req.body)
        i = ImportFiles(req.user)
        itype = data["importType"]
        if not i.get_meta(itype).get("importing", False):
            i.delete(data["fileName"], itype)
            return JsonResponse({})

        else:
            return JsonResponse({
                "errors": ["Import is in progress"],
                "files": i.get_all()
            })

    @staticmethod
    def extract_archive(
        path, filename=None, output_dir=None, delete=True, ignore_subfolders=False
    ):
        """
        Automatically extracts zip or tar archive

        :param path: path to the archive
        :param filename: has to be specified in case the filename from path is not real
            (e.g. uploaded to server in form tmpxyz.upload), otherwise zip file won't be recognized
        :param output_dir: path to folder where the archive should be extracted,
            if not specified will be created by tempfile
        :param delete: if the original file should be deleted
        :return: output_dir
        """
        filename = filename if filename else os.path.basename(path)
        filename_split = os.path.splitext(filename)

        if len(filename_split) > 1:
            fn, ext = os.path.splitext(filename)
            ext = ext.lower()

        if ext == ".zip":
            output_dir = output_dir if output_dir else tempfile.mkdtemp()
            with zipfile.ZipFile(path.temporary_file_path(), 'r') as zip_ref:
                if ignore_subfolders:
                    for zip_info in zip_ref.infolist():
                        if zip_info.filename[-1] == '/':
                            continue
                        zip_info.filename = os.path.basename(zip_info.filename)
                        zip_ref.extract(zip_info, output_dir)
                else:
                    zip_ref.extractall(output_dir)
        elif tarfile.is_tarfile(path):
            output_dir = output_dir if output_dir else tempfile.mkdtemp()
            with tarfile.open(path.temporary_file_path(), "r:*") as tar:
                if ignore_subfolders:
                    for zip_info in tar.infolist():
                        if zip_info.filename[-1] == '/':
                            continue
                        zip_info.filename = os.path.basename(zip_info.filename)
                        tar.extract(zip_info, output_dir)
                else:
                    tar.extractall(output_dir)
        else:
            raise Exception("Only zip/gtar archives can be extracted")

        if delete:
            os.remove(path.temporary_file_path())

        return output_dir
