import json
import datetime
import re
import types
import os
import tempfile
import math
import abc
import csv
import io
import abc
from collections import OrderedDict

import pandas
from bitarray import bitarray
from bitarray.util import ba2hex

from django.http import JsonResponse, HttpResponse, StreamingHttpResponse, HttpResponseBadRequest
from django.views.generic import TemplateView, UpdateView
from django.views import View
from django.apps import apps
from django.urls import reverse, reverse_lazy  # , path
from django.db import models
from django.contrib.auth import authenticate, logout, login
from django.contrib.auth import get_user_model
from django.contrib.messages import success as msgs
from django.template.response import TemplateResponse
from django.http import Http404
from django.contrib.contenttypes import models as ctt_models

from django_utils.urls import path as ppath

from . import forms
from . import models as screenx_models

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

class ExportFormat(abc.ABC):

    def __init__(self, exports=None):
        self.exports = exports

    @abc.abstractproperty
    def name(self):
        pass

    @abc.abstractproperty
    def extension(self):
        pass

    streaming = False
    serialize_many = False
    join = ""
    content_type = "application/octet-stream"

    # overrides for default browse settings
    include = None
    exclude = None

    @abc.abstractmethod
    def format(cls, obj, batch_idx, batches, object_idx=None, objects=None):
        pass


class ExportJSON(ExportFormat):
    name = "json"
    label = "JSON"
    extension = ".json"
    streaming = True
    join = "\n"
    content_type = "application/json"

    allowed_types = (str, int, float, bool, type(None), list, dict)

    # @classmethod
    # def val(cls, v):
    #     if isinstance(v, list):
    #         return cls.filter_list(v)
    #     elif isinstance(v, dict):
    #         return cls.filter_dict(v)
    #     else:
    #         return v

    # @classmethod
    # def filter_dict(cls, d):
    #     return {
    #         k: cls.val(v) for k, v in d.items() if isinstance(v, cls.allowed_types)
    #     }

    # @classmethod
    # def filter_list(cls, lst):
    #     return [cls.val(i) for i in lst if isinstance(i, cls.allowed_types)]

    def format(self, obj, batch_idx, batches, object_idx, objects):
        # res = json.dumps(self.filter_dict(obj))
        res = json.dumps(obj)
        if batch_idx == 0 and object_idx == 0:
            res = f"[\n{res}"
        if batch_idx == batches - 1 and object_idx == objects - 1:
            res = f"{res}\n]"
        return res


class ExportCSV(ExportFormat):
    name = "csv"
    extension = ".csv"
    label = "CSV"
    streaming = True
    join = "\n"
    serialize_many = True

    default_headers = None
    content_type = "text/csv"

    handle_header = {}
    exclude_headers = set()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.headers = self.default_headers
        self.headers_extended = False

    def ensure_headers(self, objs):
        if not self.headers:
            self.headers = list([key for key in objs[0].keys() if key not in self.exclude_headers])
        if not self.headers_extended:
            self.headers_extended = True
            self.headers.extend(self.handle_header.keys())

    def get_row(self, obj):
        row = {}
        for h in self.headers:
            handle = self.handle_header.get(h)
            if handle:
                val = handle(obj)
            else:
                val = obj.get(h)
            if val is not None and not isinstance(val, (list, dict)):
                row[h] = val
        return row

    def format(self, objs, batch_idx, batches):
        self.ensure_headers(objs)

        sio = io.StringIO()
        writer = csv.DictWriter(sio, fieldnames=self.headers)
        if batch_idx == 0:
            writer.writeheader()
        for obj in objs:
            writer.writerow(self.get_row(obj))
        return sio.getvalue()


class ExportXLS(ExportFormat):

    name = "excel"
    label = "Excel"
    extension = ".xlsx"
    serialize_many = True
    content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    def format(self, objs):
        csv_format = self.exports["csv"]()
        csv_format.ensure_headers(objs)
        bio = io.BytesIO()
        headers = csv_format.headers
        with pandas.ExcelWriter(bio, engine='xlsxwriter') as writer:
            rows = []
            for obj in objs:
                row_dict = csv_format.get_row(obj)
                row = [
                    row_dict.get(h, "") for h in headers
                ]
                rows.append(row)
            df = pandas.DataFrame(rows, columns=headers)
            df.to_excel(writer, index=False)
        return bio.getvalue()


class Browse(TemplateView, abc.ABC):

    template_name = "base.html"
    bundle = "browse"
    # model = None
    # serializer = None

    @abc.abstractproperty
    def model(self):
        pass

    @abc.abstractproperty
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

    exports = OrderedDict([
        ("csv", ExportCSV),
        ("excel", ExportXLS),
        ("json", ExportJSON),
    ])

    @classmethod
    def browse_cfg(cls):
        return {
            "idlist": reverse(f"{cls.app_namespace}:idlist"),
            "getObjects": reverse(f"api:{cls.model.__name__}-list"),
            "detail": reverse(f"{cls.app_namespace}:detail", args=("0000", )),
            "getFilters": reverse(f"{cls.app_namespace}:get-filters"),
            "filter": reverse(f"{cls.app_namespace}:filter", args=("0000",)),
            "sort": reverse(f"{cls.app_namespace}:sort", args=("0000",)),
            "rowComponent": cls.row_component,
            "detailComponent": cls.detail_component,
            "prePaginationComponent": cls.pre_pagination_component,
            "postPaginationComponent": cls.post_pagination_component,
            "include": cls.browse_include,
            "exclude": cls.browse_exclude,
            "detailInclude": cls.detail_include,
            "fields": cls.model.fields(),
            "objecttype": ctt_models.ContentType.objects.get_for_model(cls.model).id,
            "export": [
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
                    ).data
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

    # @classmethod
    # def get_objects_post(cls, objects):
    #     pass

    # key: function(objs) - enrich objects
    # enrich = {}

    # @classmethod
    # def list_objects(cls, query, enrich, fk=True):
    #     res = []
    #     if fk:
    #         query = query.select_related()
    #     for obj in query:
    #         res.append(obj.as_json(fk))
    #     for e in enrich:
    #         # cls.get_objects_post(res)
    #         cls.enrich[e](res, cls.model)
    #     return res

    # @classmethod
    # def get_objects(cls, req):
    #     ids = req.GET.getlist("ids[]")
    #     enrich = req.GET.getlist("enrich[]")
    #     fk = bool(int(req.GET.get("fk", "1")))
    #     id2idx = {id: idx for idx, id in enumerate(ids)}
    #     query = cls.model.objects.filter(pk__in=ids)
    #     res = cls.list_objects(query, enrich, fk)
    #     res.sort(key=lambda x: id2idx[str(x["pk"])])
    #     return JsonResponse({
    #         "results": res,
    #     })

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
    def filter_attr_string(cls, attr, value, mode="contains", **kwargs):
        return cls.model.objects.filter(**{
            f"{attr}__i{mode}": value
        }).values_list("pk", flat=True)

    @staticmethod
    def num_filter(attr, value, value2=None, mode="exact"):
        if mode == "range":
            f = {
                f"{attr}__gte": value,
                f"{attr}__lte": value2,
            }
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
                attr: value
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


def model_autocomplete(req):
    m = req.GET["model"]
    app, model_name = m.split(".")
    app = apps.get_app_config(app)
    model = app.get_model(model_name)
    pk = req.GET.get("pk")
    if pk:
        return JsonResponse({
            "object": model.objects.get(pk=pk).as_json()
        })
    query = req.GET["q"]
    get_all = False
    if query == "__GET__":
        if model.objects.all().count() <= 50:
            get_all = True
        else:
            return JsonResponse({
                "results": False,
            })
    q = models.Q()
    if not get_all:
        fields = []
        for field in model._meta.fields:
            if isinstance(field, models.CharField):
                fields.append(field.attname)

        for qp in re.split(r"\s+", query):
            oq = models.Q()
            for field in fields:
                oq |= models.Q(**{f"{field}__icontains": qp})
            intval = None
            try:
                intval = int(qp)
            except ValueError:
                pass
            oq |= models.Q(pk=intval)
            q &= oq
    res = []
    for obj in model.objects.filter(q).select_related():
        res.append(obj.as_json())
    return JsonResponse({
        "results": res,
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
